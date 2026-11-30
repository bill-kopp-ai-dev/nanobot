"""Bounded observation coverage: an observation never waits behind a call.

A managed tool call holds the server lock for up to 150 s. The WebUI lists
every server, so an observation that waited for that lock would blow the
browser's read budget and blank the page.
"""

from __future__ import annotations

import threading
import time

import pytest

from nanobot.mcp_docker import broker, service
from nanobot.mcp_docker.contracts import DockerHostConfig, DockerImageSource

CACHED_INSTANT = "2026-11-30T00:00:00+00:00"


def _server() -> broker.ManagedServer:
    return broker.ManagedServer(
        "fixture",
        DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        DockerHostConfig(mounts=[], network="none"),
    )


def _hold_lock(server: broker.ManagedServer) -> tuple[threading.Event, threading.Event, threading.Thread]:
    """Hold the server lock from another thread, like an in-flight tool call."""
    held = threading.Event()
    release = threading.Event()

    def hold() -> None:
        with server.lock:
            held.set()
            release.wait(timeout=5)

    worker = threading.Thread(target=hold, daemon=True)
    worker.start()
    assert held.wait(timeout=2)
    return held, release, worker


def test_fresh_cache_is_served_without_taking_the_server_lock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A snapshot inside its TTL is served before the lock is even attempted."""
    server = _server()
    monkeypatch.setitem(broker._STORE, "fixture", server)
    payload = {"source": server.source.model_dump(mode="json")}
    cached = {
        "dockerObservation": "running",
        "mcpConnectivity": "connected",
        "tools": ["forecast"],
        "observedAt": CACHED_INSTANT,
        "observationStale": False,
    }
    server.observation_cache = cached
    server.observation_cache_at = time.monotonic()

    def fail(_server_id: str) -> dict:
        raise AssertionError("a fresh cache must not trigger a new observation")

    monkeypatch.setattr(broker, "_observe_uncached", fail)
    _, release, worker = _hold_lock(server)
    try:
        result = broker._observe("fixture", payload)
    finally:
        release.set()
        worker.join(timeout=2)

    assert result == cached


def test_observation_serves_a_stale_snapshot_when_the_server_lock_is_busy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The observation returns within its budget and marks the snapshot stale."""
    server = _server()
    monkeypatch.setitem(broker._STORE, "fixture", server)
    monkeypatch.setattr(broker, "_OBSERVATION_LOCK_TIMEOUT_S", 0.2)
    payload = {"source": server.source.model_dump(mode="json")}
    server.observation_cache = {
        "dockerObservation": "running",
        "mcpConnectivity": "connected",
        "tools": ["forecast"],
        "observedAt": CACHED_INSTANT,
        "observationStale": False,
    }
    server.observation_cache_at = time.monotonic() - broker._OBSERVATION_CACHE_TTL_S - 1

    def fail(_server_id: str) -> dict:
        raise AssertionError("a busy server lock must not run a new observation")

    monkeypatch.setattr(broker, "_observe_uncached", fail)
    _, release, worker = _hold_lock(server)
    try:
        started = time.monotonic()
        result = broker._observe("fixture", payload)
        elapsed = time.monotonic() - started
    finally:
        release.set()
        worker.join(timeout=2)

    assert elapsed < 1.0
    assert result["observationStale"] is True
    assert result["mcpConnectivity"] == "connected"
    # The instant belongs to the cached observation, not to this attempt.
    assert result["observedAt"] == CACHED_INSTANT


def test_observation_without_a_cache_reports_unknown_instead_of_blocking(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no snapshot to serve, the observation is unknown and explained."""
    server = _server()
    monkeypatch.setitem(broker._STORE, "fixture", server)
    monkeypatch.setattr(broker, "_OBSERVATION_LOCK_TIMEOUT_S", 0.2)
    payload = {"source": server.source.model_dump(mode="json")}

    _, release, worker = _hold_lock(server)
    try:
        started = time.monotonic()
        result = broker._observe("fixture", payload)
        elapsed = time.monotonic() - started
    finally:
        release.set()
        worker.join(timeout=2)

    assert elapsed < 1.0
    assert result["dockerObservation"] == "unknown"
    assert result["mcpConnectivity"] == "unknown"
    assert result["observationStale"] is True
    assert result["observationError"]


def test_the_next_call_to_the_same_server_still_works_after_a_stale_observation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stale observation must not leave the server unusable."""
    server = _server()
    monkeypatch.setitem(broker._STORE, "fixture", server)
    monkeypatch.setattr(broker, "_OBSERVATION_LOCK_TIMEOUT_S", 0.2)
    monkeypatch.setattr(broker, "image_reference", lambda _source: "fixture")
    monkeypatch.setattr(broker, "_inspect", lambda _server_id: {
        "State": {"Running": True}, "HostConfig": {"NetworkMode": "none"}, "Mounts": [],
    })
    monkeypatch.setattr(broker, "_discover", lambda _server_id: ["forecast"])
    payload = {"source": server.source.model_dump(mode="json")}

    _, release, worker = _hold_lock(server)
    try:
        stale = broker._observe("fixture", payload)
    finally:
        release.set()
        worker.join(timeout=2)

    assert stale["observationStale"] is True
    fresh = broker._observe("fixture", payload)
    assert fresh["observationStale"] is False
    assert fresh["mcpConnectivity"] == "connected"
    assert fresh["observedAt"] != CACHED_INSTANT


def test_observation_budgets_stay_inside_the_browser_read_budget() -> None:
    """The list budget must leave room under the WebUI's 20 s read timeout."""
    assert broker._OBSERVATION_CACHE_TTL_S == 10.0
    assert broker._OBSERVATION_LOCK_TIMEOUT_S == 10.0
    assert service._OBSERVATION_TOTAL_BUDGET_S == 15.0
    assert service._OBSERVATION_MAX_WORKERS == 8
    assert broker._OBSERVATION_LOCK_TIMEOUT_S < service._OBSERVATION_TOTAL_BUDGET_S
    assert service._OBSERVATION_TOTAL_BUDGET_S <= 20.0


def test_one_snapshot_counts_one_attach_per_discovery_request(monkeypatch: pytest.MonkeyPatch) -> None:
    """An uncached snapshot attaches once per discovery request; a cache hit attaches none."""
    attaches: list[str] = []

    def exchange(server_id: str, request: dict) -> tuple[dict, dict] | dict:
        attaches.append(request["method"])
        if request["method"] == "tools/list":
            body = {"result": {"tools": [{"name": "notes_read"}]}}
            handshake = {"result": {"capabilities": {"resources": {}, "prompts": {}}}}
            return (handshake, body) if request["id"] == 2 else body
        return {"result": {request["method"].split("/")[0]: []}}

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange)
    monkeypatch.setattr(broker, "_exchange", lambda server_id, request: exchange(server_id, request))
    server = broker.ManagedServer(
        "notes",
        DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        DockerHostConfig(mounts=[], network="none"),
    )
    broker._STORE["notes"] = server
    try:
        started = time.perf_counter()
        names = broker._discover("notes")
        elapsed_s = time.perf_counter() - started
    finally:
        broker._STORE.pop("notes", None)

    assert names == ["notes_read"]
    assert attaches == [
        "tools/list", "resources/list", "resources/templates/list", "prompts/list",
    ]
    assert elapsed_s < 1.0
