from __future__ import annotations

import http.server
import json
import os
import subprocess
import threading
import urllib.error
import uuid
from io import StringIO
from urllib.request import Request, urlopen

import pytest
from loguru import logger

from nanobot.agent.hook import AgentHookContext
from nanobot.agent.progress_hook import AgentProgressHook
from nanobot.events import AgentEvent, EventSink
from nanobot.mcp_docker import broker
from nanobot.providers.base import ToolCallRequest

# The broker's default ceiling for a spawned MCP container.
MCP_MEMORY_LIMIT_BYTES = 1024 * 1024 * 1024


def _without_observed_at(result: dict[str, object]) -> dict[str, object]:
    """Drop the observation instant so a snapshot can be compared as a whole."""
    return {key: value for key, value in result.items() if key != "observedAt"}


def test_docker_client_29_can_target_engine27_but_engine29_is_fixture_only() -> None:
    assert broker._supported_docker_versions("29.2.0|27.5.1", allow_engine29=False)
    assert not broker._supported_docker_versions("29.2.0|29.7.2", allow_engine29=False)
    assert broker._supported_docker_versions("29.2.0|29.7.2", allow_engine29=True)


def test_container_lookup_distinguishes_absent_from_engine_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "docker", lambda *_args: (_ for _ in ()).throw(broker.BrokerError("Docker object not found", 404)))
    assert broker._inspect("weather") is None

    def unavailable(*_args: str) -> str:
        raise broker.BrokerError("Docker operation failed (1)", 503)

    monkeypatch.setattr(broker, "docker", unavailable)
    with pytest.raises(broker.BrokerError) as failure:
        broker._inspect("weather")
    assert failure.value.status == 503


def test_mcp_responses_must_match_their_request_id() -> None:
    broker._validate_mcp_response_id({"id": 41}, {"id": 41, "result": {}})
    with pytest.raises(broker.BrokerError, match="response ID mismatch"):
        broker._validate_mcp_response_id({"id": 41}, {"id": 42, "result": {}})


@pytest.mark.parametrize(
    ("failure", "message"),
    [("timeout", "response timed out"), ("eof", "closed transport")],
)
def test_mcp_attach_is_reaped_after_eof_or_timeout(
    monkeypatch: pytest.MonkeyPatch, failure: str, message: str,
) -> None:
    class Input:
        closed = False

        def write(self, _value: str) -> None:
            return None

        def flush(self) -> None:
            return None

        def close(self) -> None:
            self.closed = True

    class Process:
        def __init__(self) -> None:
            read_fd, self.write_fd = os.pipe()
            self.stdin = Input()
            self.stdout = os.fdopen(read_fd, "rb", buffering=0)
            self.killed = False
            self.waited = False

        def kill(self) -> None:
            self.killed = True

        def wait(self, *, timeout: int) -> int:
            assert timeout == 5
            self.waited = True
            self.stdout.close()
            os.close(self.write_fd)
            return 0

    process = Process()
    chunks = [b'{"jsonrpc":"2.0","id":-1,"result":{"capabilities":{}}}\n']
    if failure == "eof":
        chunks.append(b"")

    def read(_fd: int, _size: int) -> bytes:
        return chunks.pop(0)

    monkeypatch.setattr(broker, "_running", lambda _server_id: True)
    monkeypatch.setattr(broker.subprocess, "Popen", lambda *_args, **_kwargs: process)
    monkeypatch.setattr(broker.os, "read", read)
    select_calls = 0

    def select(readers: list[object], _writers: list[object], _errors: list[object], _timeout: float):
        nonlocal select_calls
        select_calls += 1
        if select_calls == 1 or failure == "eof":
            return readers, [], []
        return [], [], []

    monkeypatch.setattr(broker.select, "select", select)
    with pytest.raises(broker.BrokerError, match=message):
        broker._exchange("notes", {"jsonrpc": "2.0", "id": 8, "method": "tools/list"})

    assert process.killed and process.waited and process.stdin.closed
    assert select_calls == 2


@pytest.mark.parametrize(
    ("method", "first_timeout", "second_timeout"),
    [("tools/list", 18.0, 13.0), ("tools/call", 150.0, 145.0)],
)
def test_mcp_exchange_uses_bounded_method_specific_deadline(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    first_timeout: float,
    second_timeout: float,
) -> None:
    class Input:
        closed = False

        def write(self, _value: str) -> None:
            return None

        def flush(self) -> None:
            return None

        def close(self) -> None:
            self.closed = True

    class Process:
        def __init__(self) -> None:
            read_fd, self.write_fd = os.pipe()
            self.stdin = Input()
            self.stdout = os.fdopen(read_fd, "rb", buffering=0)

        def kill(self) -> None:
            return None

        def wait(self, *, timeout: int) -> int:
            assert timeout == 5
            self.stdout.close()
            os.close(self.write_fd)
            return 0

    process = Process()
    chunks = [
        b'{"jsonrpc":"2.0","id":-1,',
        b'"result":{"capabilities":{}}}\n',
        b'{"jsonrpc":"2.0","id":8,"result":{}}\n',
    ]
    now = 100.0
    timeouts: list[float] = []

    def monotonic() -> float:
        return now

    def select(readers: list[object], _writers: list[object], _errors: list[object], timeout: float):
        nonlocal now
        timeouts.append(timeout)
        now += 5.0
        return readers, [], []

    def read(_fd: int, _size: int) -> bytes:
        return chunks.pop(0)

    monkeypatch.setattr(broker, "_running", lambda _server_id: True)
    monkeypatch.setattr(broker.subprocess, "Popen", lambda *_args, **_kwargs: process)
    monkeypatch.setattr(broker.time, "monotonic", monotonic)
    monkeypatch.setattr(broker.os, "read", read)
    monkeypatch.setattr(broker.select, "select", select)

    _handshake, response = broker._exchange_with_handshake(
        "deep-research",
        {"jsonrpc": "2.0", "id": 8, "method": method, "params": {}},
    )

    assert response == {"jsonrpc": "2.0", "id": 8, "result": {}}
    assert timeouts == [first_timeout, second_timeout, second_timeout - 5.0]
    assert process.stdin.closed


@pytest.mark.parametrize(("label", "value"), [
    ("owner", None), ("owner", "foreign"), ("managed-by", None),
    ("managed-by", "foreign"), ("server-id", "other"),
    ("instance-id", None), ("instance-id", "not-a-uuid"),
])
def test_inspect_rejects_incomplete_or_foreign_container_identity(
    monkeypatch: pytest.MonkeyPatch, label: str, value: str | None,
) -> None:
    labels = {
        "percival.mcp-docker.owner": "percival",
        "percival.mcp-docker.managed-by": "percival-broker",
        "percival.mcp-docker.server-id": "weather",
        "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000",
    }
    label_key = f"percival.mcp-docker.{label}"
    if value is None:
        labels.pop(label_key)
    else:
        labels[label_key] = value
    monkeypatch.setattr(broker, "docker", lambda *_args: json.dumps([{
        "Config": {"Labels": labels}, "Id": "container-id", "State": {"Status": "created"},
    }]))

    with pytest.raises(broker.BrokerError, match="owned by another application"):
        broker._inspect("weather")


def test_exclude_preserves_historical_container_without_complete_ownership(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "docker", lambda *args: calls.append(args) or json.dumps([{
        "Id": "foreign-container-id",
        "Config": {"Labels": {"percival.mcp-docker.server-id": "weather"}},
    }]))

    with pytest.raises(broker.BrokerError, match="owned by another application"):
        broker.action("exclude", "weather", {"expected_confirmation": "weather"})

    assert calls == [("inspect", "percival-mcp-weather")]


@pytest.mark.asyncio
async def test_operational_logs_never_include_tool_arguments() -> None:
    output = StringIO()
    sink_id = logger.add(output, level="INFO", format="{message}")
    hook = AgentProgressHook(EventSink(publish=_discard_event), log_content=True)
    context = AgentHookContext(iteration=1, messages=[], tool_calls=[
        ToolCallRequest(id="call-1", name="lookup", arguments={"query": "synthetic-secret-canary"}),
    ])
    try:
        await hook.before_execute_tools(context)
        await hook.on_provider_tool_event(context, {
            "phase": "start", "name": "provider_lookup", "call_id": "call-2",
            "arguments": {"query": "synthetic-provider-canary"},
        })
    finally:
        logger.remove(sink_id)

    logs = output.getvalue()
    assert "synthetic-secret-canary" not in logs
    assert "synthetic-provider-canary" not in logs
    assert "Tool call: lookup" in logs
    assert "Provider-hosted tool call: provider_lookup" in logs


async def _discard_event(_event: AgentEvent) -> None:
    return None


def test_discovery_paginates_and_stores_resources_templates_and_prompts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"notes": server})
    calls: list[tuple[str, object]] = []

    def exchange(_server_id: str, payload: dict[str, object]) -> dict[str, object]:
        method = str(payload["method"])
        params = payload.get("params", {})
        cursor = params.get("cursor") if isinstance(params, dict) else None
        calls.append((method, cursor))
        if method == "resources/list":
            if cursor is None:
                return {"result": {
                    "resources": [{"uri": "notes://guide/one"}], "nextCursor": "page-2",
                }}
            return {"result": {"resources": [{"uri": "notes://guide/two"}]}}
        if method == "resources/templates/list":
            return {"result": {"resourceTemplates": [
                {"uriTemplate": "research://{topic}"},
            ]}}
        if method == "prompts/list":
            return {"result": {"prompts": [{"name": "notes_create_concept"}]}}
        raise AssertionError(method)

    monkeypatch.setattr(broker, "_exchange", exchange)

    def exchange_tools_with_handshake(
        _server_id: str, payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        assert payload["method"] == "tools/list"
        return (
            {"result": {"capabilities": {"resources": {}, "prompts": {}}}},
            {"result": {"tools": [{"name": "notes_read"}]}},
        )

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_tools_with_handshake)

    assert broker._discover("notes") == ["notes_read"]
    assert server.resources == ["notes://guide/one", "notes://guide/two"]
    assert server.resource_templates == ["research://{topic}"]
    assert server.prompts == ["notes_create_concept"]
    assert server.resources_supported is True
    assert server.prompts_supported is True
    assert calls == [
        ("resources/list", None),
        ("resources/list", "page-2"),
        ("resources/templates/list", None),
        ("prompts/list", None),
    ]


def test_discovery_does_not_probe_unadvertised_optional_capabilities(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server = broker.ManagedServer(
        "fixture",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"fixture": server})
    calls: list[str] = []

    def exchange_with_handshake(
        _server_id: str, payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        method = str(payload["method"])
        calls.append(method)
        if method == "tools/list":
            return (
                {"result": {"capabilities": {"tools": {}}}},
                {"result": {"tools": [{"name": "ping"}]}},
            )
        raise AssertionError(f"unadvertised method was probed: {method}")

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_with_handshake)

    assert broker._discover("fixture") == ["ping"]
    assert calls == ["tools/list"]
    assert server.resources_supported is False
    assert server.prompts_supported is False


def test_broker_routes_only_discovered_resource_and_prompt_capabilities(
    tmp_path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("t" * 64)
    token_file.chmod(0o600)
    monkeypatch.setenv("PERCIVAL_BROKER_TOKEN_FILE", str(token_file))
    monkeypatch.setattr(broker, "_running", lambda _server_id: True)
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    server.resources = ["notes://guide/okf-v0.2"]
    server.resource_templates = ["research://{topic}"]
    server.prompts = ["notes_create_concept"]
    server.resources_supported = True
    server.prompts_supported = True
    monkeypatch.setattr(broker, "_STORE", {"notes": server})

    def exchange(_server_id: str, payload: dict[str, object]) -> dict[str, object]:
        method = payload["method"]
        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": payload.get("id"), "result": {"resources": [
                {"uri": "notes://guide/okf-v0.2"}, {"uri": "notes://hidden"},
            ]}}
        if method == "resources/templates/list":
            return {"jsonrpc": "2.0", "id": payload.get("id"), "result": {
                "resourceTemplates": [
                    {"uriTemplate": "research://{topic}"},
                    {"uriTemplate": "hidden://{topic}"},
                ],
            }}
        if method == "prompts/list":
            return {"jsonrpc": "2.0", "id": payload.get("id"), "result": {"prompts": [
                {"name": "notes_create_concept"}, {"name": "hidden_prompt"},
            ]}}
        return {"jsonrpc": "2.0", "id": payload.get("id"), "result": {"contents": []}}

    monkeypatch.setattr(broker, "_exchange", exchange)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), broker.Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        headers = {"Authorization": "Bearer " + "t" * 64}

        def post(method: str, params: dict[str, object] | None = None) -> dict[str, object]:
            request = Request(
                f"http://127.0.0.1:{httpd.server_port}/mcp/notes",
                data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode(),
                headers=headers,
                method="POST",
            )
            with urlopen(request, timeout=3) as response:
                return json.loads(response.read())

        assert post("resources/list")["result"]["resources"] == [
            {"uri": "notes://guide/okf-v0.2"},
        ]
        assert post("resources/templates/list")["result"]["resourceTemplates"] == [
            {"uriTemplate": "research://{topic}"},
        ]
        assert post("prompts/list")["result"]["prompts"] == [
            {"name": "notes_create_concept"},
        ]
        post("resources/read", {"uri": "notes://guide/okf-v0.2"})
        post("resources/read", {"uri": "research://heat+pumps"})
        post("prompts/get", {"name": "notes_create_concept", "arguments": {"topic": "test"}})
        for method, params, expected_error in (
            ("resources/read", {"uri": "notes://hidden"}, "resource unavailable"),
            ("resources/read", {"uri": "research://"}, "resource unavailable"),
            ("prompts/get", {"name": "hidden_prompt"}, "prompt unavailable"),
        ):
            with pytest.raises(urllib.error.HTTPError) as denied:
                post(method, params)
            assert json.loads(denied.value.read())["error"] == expected_error
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_actions_check_readiness_and_exclusion_confirmation(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def ready() -> object:
        calls.append("ready")
        return object()

    monkeypatch.setattr(broker, "ready", ready)
    with pytest.raises(broker.BrokerError) as failure:
        broker.action("exclude", "weather", {"expected_confirmation": "wrong"})
    assert calls == ["ready"]
    assert failure.value.status == 400


def test_authenticated_health_only_checks_broker_readiness(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(broker, "ready", lambda: calls.append("ready"))
    monkeypatch.setattr(broker, "_STORE", {})
    assert broker.action("health", "broker", {}) == {
        "ready": True, "minimumMountsSupported": True,
        "supportedNetworks": ["none", "bridge"], "appMountsSupported": True,
        "catalogAcquisitionSupported": False,
    }
    assert calls == ["ready"]
    assert broker._STORE == {}


def test_update_same_image_rejects_before_removing_container(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "_STORE", {})
    source = {"type": "local-image", "reference": "sha256:" + "a" * 64}
    broker.action("hydrate", "weather", {"source": source, "configuration": {},
                                          "active": True, "tools_disabled": [], "tools": ["forecast"]})
    monkeypatch.setattr(broker, "_remove", lambda _server: pytest.fail("unchanged image removed container"))
    with pytest.raises(broker.BrokerError, match="unchanged"):
        broker.action("update-image", "weather", {"source": source})


def test_minimum_access_spawn_checks_effective_binds(monkeypatch: pytest.MonkeyPatch) -> None:
    class NoBinds:
        def docker_args(self, mounts: list[str] | None, app_mounts: list | None = None) -> list[str]:
            assert mounts == []
            return []

    monkeypatch.setattr(broker, "ready", lambda: NoBinds())
    monkeypatch.setattr(broker, "image_reference", lambda _source: "sha256:" + "a" * 64)
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(broker, "docker", lambda *args: calls.append(args))
    monkeypatch.setattr(broker, "_running", lambda _server: True)
    inspected = {"HostConfig": {"NetworkMode": "none", "Init": True,
                                "Memory": MCP_MEMORY_LIMIT_BYTES,
                                "MemorySwap": MCP_MEMORY_LIMIT_BYTES}, "Mounts": []}
    monkeypatch.setattr(broker, "_inspect", lambda _server: inspected)
    server = broker.ManagedServer("weather", broker.DockerImageSource(
        type="local-image", reference="sha256:" + "a" * 64), broker.DockerHostConfig(mounts=[]))
    broker._spawn(server)
    assert not any("--mount" in args for args in calls)
    inspected["Mounts"] = [{"Type": "bind", "Destination": "/host"}]
    with pytest.raises(broker.BrokerError, match="unexpected binds"):
        broker._spawn(server)


def test_recovery_rebuilds_active_container_or_preserves_persistent_stop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "_STORE", {})
    removals: list[str] = []
    spawns: list[str] = []
    monkeypatch.setattr(broker, "_inspect", lambda _server: None)
    monkeypatch.setattr(broker, "_remove", lambda server_id: removals.append(server_id))
    monkeypatch.setattr(broker, "_spawn", lambda server: spawns.append(server.server_id))
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])
    source = {"type": "local-image", "reference": "sha256:" + "a" * 64}

    stopped = broker.action("recover", "weather", {
        "source": source, "configuration": {"persistent": True}, "active": True,
        "tools_disabled": [], "running": False,
    })
    running = broker.action("recover", "osm", {
        "source": source, "configuration": {}, "active": True,
        "tools_disabled": [], "running": True,
    })

    assert stopped == {"running": False, "tools": []}
    assert running == {"running": False, "tools": ["forecast"]}
    assert removals == ["weather", "osm"]
    assert spawns == ["osm"]


def test_reconcile_starts_owned_stopped_container_without_replacing_it(monkeypatch: pytest.MonkeyPatch) -> None:
    image = "sha256:" + "a" * 64
    running = False
    calls: list[tuple[str, ...]] = []

    class NoBinds:
        def docker_args(self, mounts: list[str] | None, app_mounts: list | None = None) -> list[str]:
            assert mounts == []
            return []

    def docker(*args: str) -> str:
        nonlocal running
        calls.append(args)
        if args[:2] == ("image", "inspect"):
            return image
        if args == ("start", "percival-mcp-weather"):
            running = True
        return ""

    def inspect(_server_id: str) -> dict:
        return {
            "Image": image, "State": {"Running": running},
            "Config": {"Labels": {"percival.mcp-docker.server-id": "weather",
                                  "percival.mcp-docker.owner": "percival",
                                  "percival.mcp-docker.managed-by": "percival-broker", "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000"},
                       "Env": ["TEST=value"]},
            "HostConfig": {"NetworkMode": "none", "Mounts": None, "Tmpfs": None,
                           "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"],
                           "Init": True, "Memory": MCP_MEMORY_LIMIT_BYTES,
                           "MemorySwap": MCP_MEMORY_LIMIT_BYTES},
        }

    monkeypatch.setattr(broker, "ready", lambda: NoBinds())
    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "_inspect", inspect)
    monkeypatch.setattr(broker, "docker", docker)
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])
    payload = {"source": {"type": "local-image", "reference": image},
               "configuration": {"persistent": True, "mounts": [],
                                 "env": {"TEST": {"kind": "plain", "value": "value"}}},
               "active": True, "tools_disabled": []}

    assert broker.action("reconcile", "weather", payload) == {"running": True, "tools": ["forecast"]}
    assert broker.action("reconcile", "weather", payload) == {"running": True, "tools": ["forecast"]}
    assert calls.count(("start", "percival-mcp-weather")) == 1
    assert not any(args[0] in {"rm", "run"} for args in calls)


@pytest.mark.parametrize("drift", ["image", "network", "mounts", "covers", "labels", "env",
                                    "capabilities", "init"])
def test_reconcile_rejects_stopped_container_with_configuration_drift(
    monkeypatch: pytest.MonkeyPatch, drift: str,
) -> None:
    image = "sha256:" + "a" * 64
    container = {
        "Image": image, "State": {"Running": False},
        "Config": {"Labels": {"percival.mcp-docker.server-id": "weather",
                              "percival.mcp-docker.owner": "percival",
                              "percival.mcp-docker.managed-by": "percival-broker", "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000"},
                   "Env": ["TEST=value"]},
        "HostConfig": {"NetworkMode": "none", "Mounts": [], "Tmpfs": {},
                       "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"],
                       "Init": True, "Memory": MCP_MEMORY_LIMIT_BYTES,
                       "MemorySwap": MCP_MEMORY_LIMIT_BYTES},
    }
    if drift == "image":
        container["Image"] = "sha256:" + "b" * 64
    elif drift == "network":
        container["HostConfig"]["NetworkMode"] = "bridge"
    elif drift == "mounts":
        container["HostConfig"]["Mounts"] = [{"Type": "bind", "Source": "/", "Target": "/host"}]
    elif drift == "covers":
        container["HostConfig"]["Tmpfs"] = {"/host/run": "rw,noexec,nosuid,nodev,mode=0700"}
    elif drift == "labels":
        container["Config"]["Labels"]["percival.mcp-docker.owner"] = "other"
    elif drift == "capabilities":
        container["HostConfig"]["CapDrop"] = []
    elif drift == "init":
        container["HostConfig"]["Init"] = False
    else:
        container["Config"]["Env"] = ["TEST=old"]
    class NoBinds:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(broker, "ready", lambda: NoBinds())
    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "_inspect", lambda _server: container)
    monkeypatch.setattr(broker, "docker", lambda *args: calls.append(args) or image)
    with pytest.raises(broker.BrokerError):
        broker.action("reconcile", "weather", {
            "source": {"type": "local-image", "reference": image},
            "configuration": {"mounts": [], "env": {"TEST": {"kind": "plain", "value": "value"}}},
            "active": True, "tools_disabled": [],
        })
    assert not any(args[0] in {"start", "rm", "run"} for args in calls)


def test_reconcile_stopped_container_verifies_bind_and_cover_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    image = "sha256:" + "a" * 64
    running = False
    bind = "type=bind,src=/srv/data,dst=/host/srv/data,bind-recursive=disabled"
    cover = "/host/srv/data/private:rw,noexec,nosuid,nodev,mode=0700"

    class CoveredBinds:
        def docker_args(self, mounts: list[str] | None, app_mounts: list | None = None) -> list[str]:
            assert mounts == ["/srv/data"]
            return ["--mount", bind, "--tmpfs", cover]

    container = {
        "Image": image, "State": {"Running": False},
        "Config": {"Labels": {"percival.mcp-docker.server-id": "weather",
                              "percival.mcp-docker.owner": "percival",
                              "percival.mcp-docker.managed-by": "percival-broker", "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000"}, "Env": []},
        "HostConfig": {"NetworkMode": "none", "CapDrop": ["ALL"],
                       "SecurityOpt": ["no-new-privileges"], "Init": True,
                       "Memory": MCP_MEMORY_LIMIT_BYTES,
                       "MemorySwap": MCP_MEMORY_LIMIT_BYTES,
                       "Mounts": [{"Type": "bind", "Source": "/srv/data", "Target": "/host/srv/data",
                                   "BindOptions": {"NonRecursive": True}}],
                       "Tmpfs": {"/host/srv/data/private": cover.split(":", 1)[1]}},
    }

    def docker(*args: str) -> str:
        nonlocal running
        if args[:2] == ("image", "inspect"):
            return image
        assert args == ("start", "percival-mcp-weather")
        running = True
        container["State"]["Running"] = True
        return ""

    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "ready", lambda: CoveredBinds())
    monkeypatch.setattr(broker, "_inspect", lambda _server: container)
    monkeypatch.setattr(broker, "docker", docker)
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    result = broker.action("reconcile", "weather", {
        "source": {"type": "local-image", "reference": image},
        "configuration": {"mounts": ["/srv/data"]}, "active": True, "tools_disabled": [],
    })
    assert running and result == {"running": True, "tools": ["forecast"]}


def test_start_rehydrates_broker_state_after_process_restart(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "_STORE", {})
    running = False
    docker_calls: list[tuple[str, ...]] = []

    monkeypatch.setattr(broker, "_inspect", lambda _server: {"State": {"Running": running}})
    monkeypatch.setattr(broker, "_running", lambda _server: running)

    def docker(*args: str) -> str:
        nonlocal running
        docker_calls.append(args)
        if args[:2] == ("start", "percival-mcp-weather"):
            running = True
        return ""

    monkeypatch.setattr(broker, "docker", docker)
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])
    state = {
        "source": {"type": "local-image", "reference": "sha256:" + "a" * 64},
        "configuration": {"persistent": True},
        "active": True,
        "tools_disabled": [],
        "tools": ["forecast"],
    }
    assert broker.action("status", "weather", {}) == {"registered": False}
    broker.action("hydrate", "weather", state)
    assert broker.action("status", "weather", {}) == {"registered": True}
    result = broker.action("start", "weather", {})

    assert result == {"running": True, "tools": ["forecast"]}
    assert docker_calls == [("start", "percival-mcp-weather")]
    assert broker._STORE["weather"].host.persistent is True


def test_observe_is_read_only_and_reports_docker_and_mcp_separately(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    source = {"type": "local-image", "reference": "sha256:" + "a" * 64}
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: calls.append("image"))
    monkeypatch.setattr(broker, "_inspect", lambda _server: {"State": {"Running": True}})
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    result = broker.action("observe", "weather", {"source": source})

    assert _without_observed_at(result) == {
        "dockerObservation": "running",
        "mcpConnectivity": "connected",
        "tools": ["forecast"],
        "effectiveConfiguration": {"network": "unknown", "mounts": []},
        "observationStale": False,
    }
    assert result["observedAt"]
    assert calls == ["image"]


def test_observe_reports_effective_mount_targets_without_host_source_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {
        "State": {"Running": True},
        "HostConfig": {"NetworkMode": "none"},
        "Mounts": [
            {"Type": "bind", "Source": "/host/secrets", "Destination": "/host/srv/data", "RW": True},
            {"Type": "tmpfs", "Source": "", "Destination": "/host/var/lib/docker", "RW": True},
        ],
    })
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})

    assert result["effectiveConfiguration"] == {
        "network": "none",
        "mounts": [
            {"type": "bind", "destination": "/host/srv/data", "readWrite": True},
            {"type": "tmpfs", "destination": "/host/var/lib/docker", "readWrite": True},
        ],
    }
    assert "/host/secrets" not in str(result)


def test_observe_reports_missing_image_without_claiming_container_or_mcp_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())

    def missing(_source: object) -> str:
        raise broker.ImageMissingError()

    monkeypatch.setattr(broker, "image_reference", missing)
    result = broker.action("observe", "weather", {
        "source": {"type": "local-image", "reference": "sha256:" + "a" * 64},
    })
    assert _without_observed_at(result) == {
        "dockerObservation": "image-missing", "mcpConnectivity": "unknown", "tools": [],
        "observationStale": False,
    }


def test_image_reference_translates_404_into_typed_image_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "docker", lambda *_args: (_ for _ in ()).throw(broker.BrokerError("Docker object not found", 404)))
    with pytest.raises(broker.ImageMissingError):
        broker.image_reference(broker.DockerImageSource.model_validate({
            "type": "local-image", "reference": "sha256:" + "a" * 64,
        }))


def test_observe_rejects_unknown_server_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    with pytest.raises(broker.BrokerError) as failure:
        broker.action("observe", "UPPER", {"source": {
            "type": "local-image", "reference": "sha256:" + "a" * 64,
        }})
    assert failure.value.status == 400


def test_observe_rejects_unexpected_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    with pytest.raises(broker.BrokerError) as failure:
        broker.action("observe", "weather", {"source": {
            "type": "local-image", "reference": "sha256:" + "a" * 64,
        }, "tool": "forecast"})
    assert failure.value.status == 400


def test_observe_rejects_invalid_source_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    with pytest.raises(broker.BrokerError) as failure:
        broker.action("observe", "weather", {})
    assert failure.value.status == 400


def test_observe_reports_disconnected_when_container_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {"State": {"Running": False}})

    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})
    assert _without_observed_at(result) == {
        "dockerObservation": "stopped", "mcpConnectivity": "disconnected", "tools": [],
        "effectiveConfiguration": {"network": "unknown", "mounts": []},
        "observationStale": False,
    }


def test_observe_reports_container_missing_when_inspect_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: None)

    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})
    assert _without_observed_at(result) == {
        "dockerObservation": "container-missing", "mcpConnectivity": "unknown", "tools": [],
        "observationStale": False,
    }


def test_observe_reports_disconnected_when_discover_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {"State": {"Running": True}})

    def fail_discover(_server: str) -> list[str]:
        raise broker.BrokerError("MCP tools/list returned no valid tools", 503)

    monkeypatch.setattr(broker, "_discover", fail_discover)
    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})
    assert _without_observed_at(result) == {
        "dockerObservation": "running", "mcpConnectivity": "disconnected", "tools": [],
        "effectiveConfiguration": {"network": "unknown", "mounts": []},
        "observationStale": False,
    }


def test_observe_returns_network_and_mounts_even_when_inspect_minimal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Inspect output that lacks HostConfig/Mounts must not crash and must
    report "unknown" instead of raising inside the broker."""
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {"State": {"Running": True}})
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})
    assert result["effectiveConfiguration"] == {"network": "unknown", "mounts": []}


def test_observe_reports_bridge_network_when_container_uses_bridge(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "image_reference", lambda _source: None)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {
        "State": {"Running": True},
        "HostConfig": {"NetworkMode": "bridge"},
        "Mounts": [
            {"Type": "bind", "Source": "/host", "Destination": "/host", "RW": True},
        ],
    })
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    result = broker.action("observe", "weather", {"source": {
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    }})
    assert result["effectiveConfiguration"] == {
        "network": "bridge",
        "mounts": [
            {"type": "bind", "destination": "/host", "readWrite": True},
        ],
    }


def test_spawn_uses_configured_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``--network=`` flag on the spawn ``docker run`` must come from
    ``server.host.network`` so servers that need external APIs can opt into
    ``bridge`` while the default stays ``none``."""
    invoked: list[list[str]] = []

    class _EmptyPolicy:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    monkeypatch.setattr(broker, "ready", lambda: _EmptyPolicy())

    def fake_docker(*args: str) -> str:
        invoked.append(list(args))
        return ""

    monkeypatch.setattr(broker, "docker", fake_docker)
    monkeypatch.setattr(broker, "image_reference", lambda _source: "sha256:" + "a" * 64)
    monkeypatch.setattr(broker, "_running", lambda _server: True)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {
        "HostConfig": {"NetworkMode": "bridge", "Tmpfs": {}, "Init": True,
                       "Memory": MCP_MEMORY_LIMIT_BYTES,
                       "MemorySwap": MCP_MEMORY_LIMIT_BYTES},
        "Mounts": [],
    })

    source = broker.DockerImageSource.model_validate({
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    })
    host = broker.DockerHostConfig(network="bridge")
    broker._spawn(broker.ManagedServer("agentmail", source, host))

    assert invoked, "docker run was not invoked"
    run_args = invoked[0]
    network_index = run_args.index("--network=bridge")
    # The run args must follow the established security ordering: image label
    # precedes network so a misbehaving image cannot rebind the network.
    label_index = run_args.index("percival.mcp-docker.server-id=agentmail")
    assert run_args[label_index - 1] == "--label"
    assert "percival.mcp-docker.owner=percival" in run_args
    assert "percival.mcp-docker.managed-by=percival-broker" in run_args
    instance_index = next(i for i, value in enumerate(run_args) if value.startswith("percival.mcp-docker.instance-id="))
    assert run_args[instance_index - 1] == "--label"
    instance_id = run_args[instance_index].split("=", 1)[1]
    assert str(uuid.UUID(instance_id)) == instance_id
    assert uuid.UUID(instance_id).version == 4
    assert label_index < network_index
    assert "--cap-drop=ALL" in run_args
    assert "--security-opt=no-new-privileges" in run_args
    # The manager owns the init layer: without ``--init`` the server is PID 1
    # of the namespace and the kernel never delivers SIGTERM to it, so every
    # stop pays the full grace period and ends in SIGKILL (137) instead of
    # a clean exit (143).
    assert "--init" in run_args

    # Recreating the same server keeps its name/pin but changes incarnation.
    broker._spawn(broker.ManagedServer("agentmail", source, host))
    next_args = invoked[1]
    next_instance = next(value.split("=", 1)[1] for value in next_args
                         if value.startswith("percival.mcp-docker.instance-id="))
    assert uuid.UUID(next_instance).version == 4
    assert next_instance != instance_id


def test_spawn_applies_the_memory_ceiling_to_every_mcp_container(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An MCP container must never be created without a memory bound.

    Without a ceiling the container inherits the host's whole memory, so a
    leak in one server can trigger the host OOM killer and take the gateway,
    the broker and the machine down together.
    """
    invoked: list[list[str]] = []

    class _EmptyPolicy:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    monkeypatch.setattr(broker, "ready", lambda: _EmptyPolicy())
    monkeypatch.setattr(broker, "image_reference", lambda _source: "sha256:" + "a" * 64)
    monkeypatch.setattr(broker, "docker", lambda *args: invoked.append(list(args)) or "")
    monkeypatch.setattr(broker, "_running", lambda _server: True)
    inspected = {"HostConfig": {"NetworkMode": "none", "Init": True,
                                "Memory": MCP_MEMORY_LIMIT_BYTES,
                                "MemorySwap": MCP_MEMORY_LIMIT_BYTES},
                 "Mounts": []}
    monkeypatch.setattr(broker, "_inspect", lambda _server: inspected)

    source = broker.DockerImageSource.model_validate({
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    })
    host = broker.DockerHostConfig(mounts=[])
    broker._spawn(broker.ManagedServer("weather", source, host))

    run_args = invoked[0]
    assert f"--memory={MCP_MEMORY_LIMIT_BYTES}" in run_args
    # Swap is capped at the memory limit, so an over-limit server is killed on
    # its own instead of pushing the host into swap pressure.
    assert f"--memory-swap={MCP_MEMORY_LIMIT_BYTES}" in run_args

    # A daemon that ignored the ceiling must not be accepted.
    inspected["HostConfig"]["Memory"] = 0
    with pytest.raises(broker.BrokerError, match="resource limit mismatch"):
        broker._spawn(broker.ManagedServer("weather", source, host))


def test_declared_profile_narrows_the_ceiling_and_cannot_raise_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A manifest may lower the limit for its own app; it may never raise it."""
    invoked: list[list[str]] = []

    class _EmptyPolicy:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    monkeypatch.setattr(broker, "ready", lambda: _EmptyPolicy())
    monkeypatch.setattr(broker, "image_reference", lambda _source: "sha256:" + "a" * 64)
    monkeypatch.setattr(broker, "docker", lambda *args: invoked.append(list(args)) or "")
    monkeypatch.setattr(broker, "_running", lambda _server: True)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {
        "HostConfig": {"NetworkMode": "none", "Init": True,
                       "Memory": 256 * 1024 * 1024,
                       "MemorySwap": 256 * 1024 * 1024},
        "Mounts": [],
    })

    source = broker.DockerImageSource.model_validate({
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    })
    host = broker.DockerHostConfig(mounts=[])
    broker._spawn(broker.ManagedServer(
        "weather", source, host, broker.SpawnResources(memory_mb=256)))

    assert f"--memory={256 * 1024 * 1024}" in invoked[0]

    with pytest.raises(broker.BrokerError, match="rejected by broker policy"):
        broker._spawn(broker.ManagedServer(
            "weather", source, host, broker.SpawnResources(memory_mb=4096)))


def test_stopped_container_without_a_bound_is_not_resumed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A container created before the ceiling must not be resumed unbounded."""
    image = "sha256:" + "a" * 64
    calls: list[tuple[str, ...]] = []

    class _EmptyPolicy:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    container = {
        "Image": image, "State": {"Running": False},
        "Config": {"Labels": {"percival.mcp-docker.server-id": "weather",
                              "percival.mcp-docker.owner": "percival",
                              "percival.mcp-docker.managed-by": "percival-broker", "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000"}, "Env": []},
        "HostConfig": {"NetworkMode": "none", "CapDrop": ["ALL"],
                       "SecurityOpt": ["no-new-privileges"], "Init": True,
                       "Mounts": None, "Tmpfs": None},
    }

    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "ready", lambda: _EmptyPolicy())
    monkeypatch.setattr(broker, "_inspect", lambda _server: container)
    monkeypatch.setattr(broker, "docker", lambda *args: calls.append(args) or image)
    monkeypatch.setattr(broker, "_discover", lambda _server: ["forecast"])

    with pytest.raises(broker.BrokerError, match="resource limit mismatch"):
        broker.action("reconcile", "weather", {
            "source": {"type": "local-image", "reference": image},
            "configuration": {"mounts": []}, "active": True, "tools_disabled": [],
        })
    assert not any(args[0] == "start" for args in calls)


def test_spawn_rejects_network_policy_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """If the daemon schedules the container with a different ``NetworkMode``
    than ``server.host.network``, the broker must fail closed rather than
    trust the config alone."""

    class _EmptyPolicy:
        def docker_args(self, _mounts: list[str] | None, _app_mounts: list | None = None) -> list[str]:
            return []

    monkeypatch.setattr(broker, "ready", lambda: _EmptyPolicy())
    monkeypatch.setattr(broker, "docker", lambda *_args: "")
    monkeypatch.setattr(broker, "image_reference", lambda _source: "sha256:" + "a" * 64)
    monkeypatch.setattr(broker, "_running", lambda _server: True)
    monkeypatch.setattr(broker, "_inspect", lambda _server: {
        "HostConfig": {"NetworkMode": "none", "Tmpfs": {}},
        "Mounts": [],
    })

    source = broker.DockerImageSource.model_validate({
        "type": "local-image", "reference": "sha256:" + "a" * 64,
    })
    host = broker.DockerHostConfig(network="bridge")
    with pytest.raises(broker.BrokerError) as failure:
        broker._spawn(broker.ManagedServer("agentmail", source, host))
    assert failure.value.status == 409
    assert "network policy mismatch" in failure.value.args[0]


def test_docker_host_config_accepts_bridge_and_default_still_none() -> None:
    """The contract must accept ``bridge`` as an explicit opt-in and default
    to ``none`` so a missing field is always safe."""
    assert broker.DockerHostConfig().network == "none"
    assert broker.DockerHostConfig(network="none").network == "none"
    assert broker.DockerHostConfig(network="bridge").network == "bridge"
    with pytest.raises(ValueError):
        broker.DockerHostConfig(network="host")


def test_tools_list_follows_every_pagination_cursor(monkeypatch: pytest.MonkeyPatch) -> None:
    """A server that paginates its catalogue must be seen whole."""
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"notes": server})
    pages: list[object] = []

    def exchange_with_handshake(
        _server_id: str, _payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        return (
            {"result": {"capabilities": {"tools": {}}}},
            {"result": {"tools": [{"name": "first"}], "nextCursor": "page-2"}},
        )

    def exchange(_server_id: str, payload: dict[str, object]) -> dict[str, object]:
        pages.append(payload.get("params"))
        return {"result": {"tools": [{"name": "second"}]}}

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_with_handshake)
    monkeypatch.setattr(broker, "_exchange", exchange)

    assert broker._discover("notes") == ["first", "second"]
    assert pages == [{"cursor": "page-2"}]


def test_tools_list_rejects_a_repeated_pagination_cursor(monkeypatch: pytest.MonkeyPatch) -> None:
    """A cursor that repeats would loop forever."""
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"notes": server})

    def exchange_with_handshake(
        _server_id: str, _payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        return (
            {"result": {"capabilities": {"tools": {}}}},
            {"result": {"tools": [{"name": "first"}], "nextCursor": "page-2"}},
        )

    def exchange(_server_id: str, _payload: dict[str, object]) -> dict[str, object]:
        return {"result": {"tools": [{"name": "second"}], "nextCursor": "page-2"}}

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_with_handshake)
    monkeypatch.setattr(broker, "_exchange", exchange)

    with pytest.raises(broker.BrokerError, match="invalid pagination cursor"):
        broker._discover("notes")


def test_a_transport_failure_is_not_reported_as_a_missing_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A broken transport must not masquerade as an unsupported method."""
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"notes": server})

    def exchange_with_handshake(
        _server_id: str, _payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        return (
            {"result": {"capabilities": {"resources": {}}}},
            {"result": {"tools": [{"name": "first"}]}},
        )

    def exchange(_server_id: str, _payload: dict[str, object]) -> dict[str, object]:
        raise broker.BrokerError("MCP transport failed", 503)

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_with_handshake)
    monkeypatch.setattr(broker, "_exchange", exchange)

    with pytest.raises(broker.BrokerError, match="transport failed"):
        broker._discover("notes")


def test_a_server_that_answers_with_an_error_is_treated_as_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unimplemented optional method is a missing capability, not a failure."""
    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setattr(broker, "_STORE", {"notes": server})

    def exchange_with_handshake(
        _server_id: str, _payload: dict[str, object],
    ) -> tuple[dict[str, object], dict[str, object]]:
        return (
            {"result": {"capabilities": {"resources": {}}}},
            {"result": {"tools": [{"name": "first"}]}},
        )

    def exchange(_server_id: str, _payload: dict[str, object]) -> dict[str, object]:
        return {"jsonrpc": "2.0", "id": 3, "error": {"code": -32601, "message": "Method not found"}}

    monkeypatch.setattr(broker, "_exchange_with_handshake", exchange_with_handshake)
    monkeypatch.setattr(broker, "_exchange", exchange)

    assert broker._discover("notes") == ["first"]
    assert server.resources == []
    assert server.resource_templates == []


def test_an_attach_that_does_not_end_marks_the_transport_uncertain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stuck attach must not mask the failure that caused it."""
    class Input:
        closed = False

        def write(self, _value: str) -> None:
            return None

        def flush(self) -> None:
            return None

        def close(self) -> None:
            self.closed = True

    class Process:
        def __init__(self) -> None:
            read_fd, self.write_fd = os.pipe()
            self.stdin = Input()
            self.stdout = os.fdopen(read_fd, "rb", buffering=0)
            self.killed = False

        def kill(self) -> None:
            self.killed = True

        def wait(self, *, timeout: int) -> int:
            raise subprocess.TimeoutExpired(cmd="docker attach", timeout=timeout)

    server = broker.ManagedServer(
        "notes",
        broker.DockerImageSource(type="local-image", reference="sha256:" + "a" * 64),
        broker.DockerHostConfig(),
    )
    monkeypatch.setitem(broker._STORE, "notes", server)
    monkeypatch.setattr(broker, "_running", lambda _server_id: True)
    monkeypatch.setattr(broker.subprocess, "Popen", lambda *_args, **_kwargs: Process())
    monkeypatch.setattr(broker.os, "read", lambda *_args: b"")
    monkeypatch.setattr(
        broker.select, "select", lambda readers, _writers, _errors, _timeout: (readers, [], []),
    )

    with pytest.raises(broker.BrokerError, match="closed transport"):
        broker._exchange("notes", {"jsonrpc": "2.0", "id": 8, "method": "tools/list"})

    assert server.transport_uncertain is True


def test_recover_over_a_foreign_container_leaves_the_store_untouched(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A refused recovery must not leave a half-written server behind."""
    monkeypatch.setattr(broker, "ready", lambda: object())
    monkeypatch.setattr(broker, "_STORE", {})

    def foreign(_server_id: str) -> dict:
        raise broker.BrokerError("container name owned by another application")

    monkeypatch.setattr(broker, "_inspect", foreign)

    with pytest.raises(broker.BrokerError, match="owned by another application"):
        broker.action("recover", "weather", {
            "source": {"type": "local-image", "reference": "sha256:" + "a" * 64},
            "configuration": {"mounts": []},
            "active": True,
            "tools_disabled": [],
        })

    assert broker._STORE == {}


def test_reconcile_refuses_a_stopped_container_with_a_divergent_instance_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The instance identity is part of the ownership predicate."""
    image = "sha256:" + "a" * 64
    running = False

    class NoBinds:
        def docker_args(self, mounts: list[str] | None, app_mounts: list | None = None) -> list[str]:
            assert mounts == []
            return []

    def docker(*args: str) -> str:
        nonlocal running
        if args[:2] == ("image", "inspect"):
            return image
        if args == ("start", "percival-mcp-weather"):
            running = True
        return ""

    def inspect(_server_id: str) -> dict:
        return {
            "Image": image, "State": {"Running": running},
            "Config": {"Labels": {
                "percival.mcp-docker.server-id": "weather",
                "percival.mcp-docker.owner": "percival",
                "percival.mcp-docker.managed-by": "percival-broker",
            }, "Env": ["TEST=value"]},
            "HostConfig": {"NetworkMode": "none", "Mounts": None, "Tmpfs": None,
                           "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"],
                           "Init": True, "Memory": MCP_MEMORY_LIMIT_BYTES,
                           "MemorySwap": MCP_MEMORY_LIMIT_BYTES},
        }

    monkeypatch.setattr(broker, "ready", lambda: NoBinds())
    monkeypatch.setattr(broker, "_STORE", {})
    monkeypatch.setattr(broker, "_inspect", inspect)
    monkeypatch.setattr(broker, "docker", docker)

    with pytest.raises(broker.BrokerError, match="configuration mismatch"):
        broker.action("reconcile", "weather", {
            "source": {"type": "local-image", "reference": image},
            "configuration": {"mounts": []},
            "active": True,
            "tools_disabled": [],
        })
