"""Compose and the broker agree on one container state bind."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml

from nanobot.mcp_docker import broker
from nanobot.mcp_docker.mount_policy import MountPolicy
from nanobot.product import CONTAINER_STATE_DIR

ROOT = Path(__file__).resolve().parents[2]
STATE = "/srv/percival-state"
TOKEN = f"{STATE}/mcp-docker/broker-token"
_DECLARED = "${PERCIVAL_STATE_HOST_PATH:?Set absolute persisted host state path}"


def test_compose_state_binds_use_the_container_state_directory() -> None:
    assert CONTAINER_STATE_DIR == "/home/nanobot/.percival"
    base = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    overlay = yaml.safe_load((ROOT / "docker-compose.mcp-broker.yml").read_text(encoding="utf-8"))
    services = base["services"]
    for name in ("nanobot-gateway", "nanobot-api", "nanobot-cli"):
        state = _state_binds(services[name])
        assert state == [{"type": "bind", "source": "~/.percival", "target": CONTAINER_STATE_DIR}]
    assert f"{CONTAINER_STATE_DIR}/api-workspace" in services["nanobot-api"]["command"]

    overlay_services = overlay["services"]
    for name in ("nanobot-gateway", "nanobot-api", "nanobot-cli"):
        state = _state_binds(overlay_services[name])
        assert state == [{"type": "bind", "source": _DECLARED, "target": CONTAINER_STATE_DIR}]
    broker_targets = [item["target"] for item in _binds(overlay_services["percival-mcp-broker"])]
    assert CONTAINER_STATE_DIR not in broker_targets

    for name in ("docker-compose.yml", "docker-compose.mcp-broker.yml"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "/home/nanobot/.nanobot" not in text


def test_broker_accepts_one_declared_state_bind(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mounts = [
        {"Type": "bind", "Source": "/var/run/docker.sock", "Destination": "/var/run/docker.sock"},
        {"Type": "bind", "Source": STATE, "Destination": CONTAINER_STATE_DIR},
    ]
    _ready_env(monkeypatch, tmp_path, mounts)

    policy = broker.ready()

    assert isinstance(policy, MountPolicy)
    assert STATE in policy.protected


@pytest.mark.parametrize(
    "mounts",
    [
        [{"Type": "bind", "Source": "/srv/other", "Destination": CONTAINER_STATE_DIR}],
        [{"Type": "bind", "Source": STATE, "Destination": "/home/nanobot/.nanobot"}],
        [
            {"Type": "bind", "Source": STATE, "Destination": CONTAINER_STATE_DIR},
            {"Type": "bind", "Source": "/srv/other", "Destination": CONTAINER_STATE_DIR},
        ],
        [{"Type": "volume", "Source": STATE, "Destination": CONTAINER_STATE_DIR}],
        [],
    ],
)
def test_broker_state_bind_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, mounts: list[dict[str, str]],
) -> None:
    _ready_env(monkeypatch, tmp_path, mounts)

    with pytest.raises(broker.BrokerError) as caught:
        broker.ready()

    assert caught.value.status == 503
    cause = caught.value.__cause__
    assert isinstance(cause, ValueError)
    assert str(cause) == "gateway state mount does not match host inventory"


def _state_binds(service: dict[str, object]) -> list[dict[str, object]]:
    return [item for item in _binds(service) if item.get("target") == CONTAINER_STATE_DIR]


def _binds(service: dict[str, object]) -> list[dict[str, object]]:
    volumes = service.get("volumes")
    if not isinstance(volumes, list):
        return []
    found: list[dict[str, object]] = []
    for item in volumes:
        if isinstance(item, dict) and item.get("type") == "bind":
            found.append(
                {"type": item.get("type"), "source": item.get("source"), "target": item.get("target")}
            )
    return found


def _ready_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, mounts: list[dict[str, str]]) -> None:
    host = tmp_path / "host"
    (host / "var" / "lib" / "docker").mkdir(parents=True)
    socket = host / "var" / "run" / "docker.sock"
    socket.parent.mkdir(parents=True)
    socket.touch()
    mountinfo = tmp_path / "mountinfo"
    mountinfo.write_text("1 0 0:1 / / rw - ext4 /dev/sda rw\n", encoding="utf-8")
    monkeypatch.setenv("DOCKER_HOST", "unix:///var/run/docker.sock")
    monkeypatch.setenv("DOCKER_BIN", broker.DOCKER)
    monkeypatch.delenv("PERCIVAL_DISPOSABLE_ENGINE29", raising=False)
    monkeypatch.setenv("PERCIVAL_HOST_MOUNTINFO", os.fspath(mountinfo))
    monkeypatch.setenv("PERCIVAL_STATE_HOST_PATH", STATE)
    monkeypatch.setenv("PERCIVAL_TOKEN_HOST_PATH", TOKEN)
    monkeypatch.setenv("PERCIVAL_HOST_INVENTORY", os.fspath(host))
    monkeypatch.delenv("PERCIVAL_GATEWAY_CONTAINER_NAME", raising=False)

    def fake_docker(*args: str, timeout: int = 35) -> str:
        del timeout
        if args[:1] == ("version",):
            return "27.5.1|27.5.1"
        if args == ("info", "--format", "{{.DockerRootDir}}"):
            return "/var/lib/docker"
        if args == ("info", "--format", "{{json .SecurityOptions}}"):
            return "[]"
        if args[:1] == ("inspect",):
            return json.dumps([{"Mounts": mounts}])
        raise AssertionError(args)

    monkeypatch.setattr(broker, "docker", fake_docker)
