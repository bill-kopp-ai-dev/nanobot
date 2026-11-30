"""Reachable F2 configuration, authorization and domain contracts."""

from __future__ import annotations

import asyncio
import json
import stat
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from pydantic import ValidationError

from nanobot.access.credential import AccessCredential, AccessCredentialError
from nanobot.agent.tools import mcp as mcp_module
from nanobot.agent.tools.mcp import (
    MCPProvider,
    MCPToolWrapper,
    _configured_servers,
    _mcp_docker_transition_resolved,
)
from nanobot.agent.tools.registry import ToolRegistry
from nanobot.config.loader import load_config, resolve_config_env_vars, save_config
from nanobot.config.mcp_docker import (
    REDACTED_SECRET,
    DockerHostConfig,
    DockerImageSource,
    DockerServer,
    McpDockerConfig,
)
from nanobot.config.schema import Config, MCPServerConfig
from nanobot.mcp_docker import broker as broker_module
from nanobot.mcp_docker.client import BrokerClient, BrokerRejectedError, BrokerUnavailableError
from nanobot.mcp_docker.service import DockerMcpService, DomainError
from nanobot.webui.settings_services import WebUISettingsConfig

IMAGE = "sha256:" + "a" * 64
NEXT_IMAGE = "sha256:" + "b" * 64


class FakeBroker:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict]] = []
        self.fail = False

    def action(self, operation: str, server_id: str, data: dict) -> dict:
        self.calls.append((operation, server_id, data))
        if self.fail:
            raise BrokerUnavailableError("offline")
        if operation == "health":
            return {"ready": True, "minimumMountsSupported": True,
                    "supportedNetworks": ["none", "bridge"], "appMountsSupported": True,
                    "catalogAcquisitionSupported": False}
        if operation == "status":
            return {"registered": True}
        if operation == "hydrate":
            return {"registered": True}
        if operation == "observe":
            return {
                "dockerObservation": "running", "mcpConnectivity": "connected", "tools": ["second"],
                "effectiveConfiguration": {
                    "network": "none",
                    "mounts": [{"type": "bind", "destination": "/host/srv/data", "readWrite": True}],
                },
            }
        return {"running": operation not in {"stop", "deactivate", "exclude"}, "tools": ["second"]}


def payload(server_id: str, revision: int, **extra: object) -> dict:
    return {"server_id": server_id, "expected_revision": revision, **extra}


def test_config_schema_rejects_unsupported_image_version_and_missing_configuration(tmp_path: Path) -> None:
    assert DockerHostConfig(mounts=[]).model_dump()["mounts"] == []
    with pytest.raises(ValidationError):
        DockerImageSource(type="local-image", reference="ubuntu:latest")
    with pytest.raises(ValidationError):
        DockerImageSource(type="pinned-image", reference=IMAGE)
    with pytest.raises(ValidationError):
        McpDockerConfig(schema_version=2)
    with pytest.raises(ValidationError):
        McpDockerConfig(servers={"alpha": {"server_id": "alpha", "source": {"type": "local-image", "reference": IMAGE}}})
    config = load_config(tmp_path / "config.json")
    save_config(config, tmp_path / "config.json")
    assert stat.S_IMODE((tmp_path / "config.json").stat().st_mode) == 0o600
    serialized = json.loads((tmp_path / "config.json").read_text())
    assert "appMounts" not in serialized["tools"]["mcpDocker"]["configurations"]
    assert "trustedCatalogs" not in serialized["tools"]["mcpDocker"]


def test_resource_profile_reaches_the_broker_without_entering_the_schema_v1_config(
    tmp_path: Path,
) -> None:
    """The manifest profile is forwarded to the broker, never persisted locally.

    MCP config schema 1 keeps its historical serialized shape: the resource
    profile travels to the broker for it to validate against its own policy,
    and the local configuration stays exactly as it was.
    """
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload(
        "alpha", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={"mounts": []},
        resources={"memory_mb": 256},
    ))

    install_call = next(call for call in broker.calls if call[0] == "install")
    assert install_call[2]["resources"] == {"memory_mb": 256, "cpus": None}

    serialized = json.loads(path.read_text())
    configuration = serialized["tools"]["mcpDocker"]["configurations"]["alpha"]
    assert "resources" not in configuration
    assert "memoryMb" not in configuration
    assert serialized["tools"]["mcpDocker"]["schemaVersion"] == 1

    with pytest.raises(DomainError):
        domain.act("install", payload(
            "beta", 1,
            source={"type": "local-image", "reference": IMAGE},
            configuration={"mounts": []},
            resources={"memory_mb": 0},
        ))


def test_secret_roundtrip_reference_and_rollback(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    host = {"mounts": ["/srv/data"], "env": {"TOKEN": {"kind": "secret", "value": "abcdefghijklm"},
                                                  "FROM_BROKER": {"kind": "reference", "value": "${BROKER_ENV}"}}}
    result = domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE}, configuration=host))
    assert result["revision"] == 1
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    with pytest.raises(DomainError) as bool_revision:
        domain.act("configure", payload("alpha", 1, expected_server_revision=False, configuration={}))
    assert bool_revision.value.status == 400
    read = domain.list()
    assert read["servers"]["alpha"]["configuration"]["env"]["TOKEN"]["value"] == REDACTED_SECRET
    assert read["servers"]["alpha"]["configuration"]["env"]["TOKEN"]["maskHint"] == "abcd••••jklm"
    assert "abcdefghijklm" not in json.dumps(read)
    assert read["servers"]["alpha"]["dockerObservation"] == "running"
    assert read["servers"]["alpha"]["mcpConnectivity"] == "connected"
    assert read["servers"]["alpha"]["effectiveConfiguration"] == {
        "network": "none",
        "mounts": [{"type": "bind", "destination": "/host/srv/data", "readWrite": True}],
    }
    assert read["servers"]["alpha"]["tools"] == ["second"]
    assert read["servers"]["alpha"]["toolsSource"] == "observed"
    assert read["servers"]["alpha"]["savedTools"] == ["second"]
    assert read["minimumMountsSupported"] is True
    assert read["supportedNetworks"] == ["none", "bridge"]
    assert load_config(path).tools.mcp_docker.configurations["alpha"].env["TOKEN"].value == "abcdefghijklm"
    resolve_config_env_vars(load_config(path))  # broker reference is not resolved in the gateway
    with pytest.raises(DomainError) as invalid:
        domain.act("configure", payload("alpha", 1, expected_server_revision=0,
                                        configuration={"mounts": [], "env": {"NEW": {"kind": "secret", "value": REDACTED_SECRET}}}))
    assert invalid.value.status == 400
    host["env"]["TOKEN"]["value"] = REDACTED_SECRET
    domain.act("configure", payload("alpha", 1, expected_server_revision=0, configuration=host))
    assert load_config(path).tools.mcp_docker.configurations["alpha"].env["TOKEN"].value == "abcdefghijklm"
    with pytest.raises(DomainError) as conflict:
        domain.act("disable-tool", payload("alpha", 1, expected_server_revision=0, tool="first"))
    assert conflict.value.status == 409
    broker.fail = True
    with pytest.raises(BrokerUnavailableError):
        domain.act("update-image", payload("alpha", 2, expected_server_revision=1,
                                           source={"type": "local-image", "reference": NEXT_IMAGE}))
    assert load_config(path).tools.mcp_docker.revision == 2
    assert load_config(path).tools.mcp_docker.servers["alpha"].source.reference == IMAGE
    audit = (tmp_path / "mcp-docker" / "audit.jsonl").read_text()
    assert "abcdefghijklm" not in audit
    assert '"phase": "failed"' in audit
    assert stat.S_IMODE((tmp_path / "mcp-docker" / "audit.jsonl").stat().st_mode) == 0o600


def test_configure_rejects_missing_mounts(tmp_path: Path) -> None:
    """A ``configure`` payload that omits ``mounts`` must be rejected so an
    existing mount reduction cannot be silently widened to Full host access
    by a stale or buggy client."""
    path = tmp_path / "config.json"
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())
    domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE},
                                  configuration={"mounts": ["/srv/data"], "persistent": False}))
    current = domain.config.load().tools.mcp_docker.servers["alpha"]
    with pytest.raises(DomainError) as exc:
        domain.act("configure", payload("alpha", 1, expected_server_revision=current.revision,
                                        configuration={"persistent": False}))
    assert exc.value.status == 400
    assert "mounts is required" in exc.value.args[0]
    with pytest.raises(DomainError) as exc:
        domain.act("configure", payload("alpha", 1, expected_server_revision=current.revision,
                                        configuration=None))
    assert exc.value.status == 400
    assert "mounts is required" in exc.value.args[0]
    # Persisted configuration remains the reduced version.
    assert domain.config.load().tools.mcp_docker.configurations["alpha"].mounts == ["/srv/data"]


def test_schema_v1_migration_is_explicit_cas_backed_up_and_preserves_servers(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())
    domain.act("install", payload(
        "alpha", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={"mounts": [], "network": "none"},
    ))
    before = load_config(path)
    assert before.tools.mcp_docker.schema_version == 1
    with pytest.raises(DomainError, match="type MCP-Docker-v1-to-v2"):
        domain.migrate_schema(1, "wrong")
    with pytest.raises(DomainError) as conflict:
        domain.migrate_schema(0, "MCP-Docker-v1-to-v2")
    assert conflict.value.status == 409

    result = domain.migrate_schema(1, "MCP-Docker-v1-to-v2")

    after = load_config(path).tools.mcp_docker
    assert after.schema_version == 2
    assert after.revision == 2
    assert after.installation_id == result["installationId"]
    assert "alpha" in after.servers
    snapshot = path.parent / "mcp-docker" / "backups" / result["backupId"] / "config-v1.json"
    assert stat.S_IMODE(snapshot.stat().st_mode) == 0o600
    backup = json.loads(snapshot.read_text())
    assert backup["tools"]["mcpDocker"]["schemaVersion"] == 1
    assert "appMounts" not in backup["tools"]["mcpDocker"]["configurations"]["alpha"]

    restored = domain.restore_schema_v1(
        result["backupId"], 2, f"restore:{result['backupId']}",
    )
    assert restored["schemaVersion"] == 1
    assert restored["revision"] == 3
    assert load_config(path).tools.mcp_docker.servers["alpha"].source.reference == IMAGE


def test_configure_requires_server_confirmation_to_widen_access_and_audits_change(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE},
                                   configuration={"mounts": ["/srv/data"], "network": "none"}))
    initial_calls = len(broker.calls)

    for confirmation in (None, "wrong"):
        extra = {} if confirmation is None else {"expected_confirmation": confirmation}
        with pytest.raises(DomainError, match="confirmation must equal server_id") as exc:
            domain.act("configure", payload(
                "alpha", 1, expected_server_revision=0, **extra,
                configuration={"mounts": None, "network": "none"},
            ))
        assert exc.value.status == 400
        assert len(broker.calls) == initial_calls
        assert domain.config.load().tools.mcp_docker.configurations["alpha"].mounts == ["/srv/data"]

    domain.act("configure", payload(
        "alpha", 1, expected_server_revision=0, expected_confirmation="alpha",
        configuration={"mounts": None, "network": "none"},
    ))
    assert domain.config.load().tools.mcp_docker.configurations["alpha"].mounts is None
    events = domain.list()["history"]
    assert any(event.get("scope_change") == "host_mounts_to_full" and event["phase"] == "committed"
               for event in events)
    audit = (tmp_path / "mcp-docker" / "audit.jsonl").read_text()
    assert '"scope_change": "host_mounts_to_full"' in audit
    assert "/srv/data" not in audit


def test_update_image_with_same_identity_is_rejected_for_fresh_server(tmp_path: Path) -> None:
    """After a fresh ``install`` the very first ``update-image`` with the
    same image identity must be rejected so callers cannot trigger a no-op
    broker removal/recreate cycle."""
    path = tmp_path / "config.json"
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())
    domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE},
                                  configuration={"persistent": True}))
    current = domain.config.load().tools.mcp_docker.servers["alpha"]
    with pytest.raises(DomainError) as exc:
        domain.act("update-image", payload("alpha", 1, expected_server_revision=current.revision,
                                           source={"type": "local-image", "reference": IMAGE}))
    assert exc.value.status == 409
    assert "unchanged" in exc.value.args[0]


def test_eight_families_and_cas(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    revision = 0
    server_revision = None

    def act(name: str, **extra: object) -> dict:
        nonlocal revision, server_revision
        value = domain.act(name, payload("weather", revision, **(
            {"expected_server_revision": server_revision} if server_revision is not None else {}
        ), **extra))
        revision = value["revision"]
        if name != "exclude":
            server_revision = domain.config.load().tools.mcp_docker.servers["weather"].revision
        return value

    act("install", source={"type": "local-image", "reference": IMAGE}, configuration={"persistent": True})
    act("disable-tool", tool="first")
    assert broker.calls[-2][0] == "status"
    assert broker.calls[-1][0] == "disable-tool"
    assert domain.config.load().tools.mcp_docker.servers["weather"].tools_disabled == ["first"]
    act("update-image", source={"type": "local-image", "reference": NEXT_IMAGE})
    assert domain.config.load().tools.mcp_docker.servers["weather"].tools_disabled == []
    act("enable-tool", tool="first")
    act("configure", configuration={"persistent": True, "mounts": ["/srv/data"]})
    act("restart")
    act("stop")
    assert domain.list()["servers"]["weather"]["state"] == "stopped-persistent"
    act("start")
    act("deactivate")
    with pytest.raises(DomainError):
        act("start")
    act("activate")
    with pytest.raises(DomainError):
        act("exclude", expected_confirmation="not-weather")
    backup_dir = act("exclude", expected_confirmation="weather")["backup"]
    assert domain.list()["servers"] == {}
    backups_root = tmp_path / "mcp-docker" / "backups"
    backups = list(backups_root.iterdir())
    assert len(backups) == 2
    assert stat.S_IMODE(backups_root.stat().st_mode) == 0o700
    for backup in backups:
        assert stat.S_IMODE(backup.stat().st_mode) == 0o700
        assert stat.S_IMODE((backup / "manifest.json").stat().st_mode) == 0o600
    backup_actions = {item["action"] for item in domain.list()["backups"]}
    assert backup_actions == {"update-image", "exclude"}
    with pytest.raises(DomainError, match="confirmation must equal server_id"):
        domain.restore_backup(Path(str(backup_dir)), revision, "not-weather")
    restored = domain.restore_backup(Path(str(backup_dir)), revision, "weather")
    assert restored["state"] == "running"
    assert domain.list()["servers"]["weather"]["source"]["reference"] == NEXT_IMAGE
    with pytest.raises(DomainError) as overwrite:
        domain.restore_backup(Path(str(backup_dir)), revision + 1, "weather")
    assert overwrite.value.status == 409
    with pytest.raises(DomainError) as stale:
        domain.act("install", payload("weather", 0, source={"type": "local-image", "reference": IMAGE}, configuration={}))
    assert stale.value.status == 409


def test_noop_update_and_stopped_persistent_edits_never_reach_broker(tmp_path: Path) -> None:
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(tmp_path / "config.json"), broker)
    domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE},
                                  configuration={"persistent": True, "mounts": []}))
    assert domain.list()["servers"]["alpha"]["configuration"]["mounts"] == []
    calls = len(broker.calls)
    with pytest.raises(DomainError, match="unchanged"):
        domain.act("update-image", payload("alpha", 1, expected_server_revision=0,
                                           source={"type": "local-image", "reference": IMAGE}))
    assert len(broker.calls) == calls
    assert domain.list()["backups"] == []
    domain.act("stop", payload("alpha", 1, expected_server_revision=0))
    calls = len(broker.calls)
    for action, fields in (("configure", {"configuration": {"persistent": True, "mounts": []}}),
                           ("update-image", {"source": {"type": "local-image", "reference": NEXT_IMAGE}})):
        with pytest.raises(DomainError, match="start the persistent"):
            domain.act(action, payload("alpha", 2, expected_server_revision=1, **fields))
    assert len(broker.calls) == calls
    assert domain.list()["servers"]["alpha"]["state"] == "stopped-persistent"


def test_new_gateway_does_not_advertise_modes_from_older_broker_health(tmp_path: Path) -> None:
    class OldBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation == "health":
                return {"ready": True}
            return super().action(operation, server_id, data)

    domain = DockerMcpService(WebUISettingsConfig(tmp_path / "config.json"), OldBroker())
    read = domain.list()
    assert read["brokerStatus"] == {"status": "ready"}
    assert read["minimumMountsSupported"] is False
    assert read["supportedNetworks"] == ["none"]


def test_domain_rehydrates_broker_registry_only_when_process_state_is_missing(tmp_path: Path) -> None:
    class RestartedBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation == "status":
                self.calls.append((operation, server_id, data))
                return {"registered": False}
            return super().action(operation, server_id, data)

    broker = RestartedBroker()
    domain = DockerMcpService(WebUISettingsConfig(tmp_path / "config.json"), broker)
    domain.act("install", payload(
        "weather", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={"persistent": True, "network": "bridge"},
    ))
    current = domain.config.load().tools.mcp_docker
    domain.act("disable-tool", payload(
        "weather", current.revision,
        expected_server_revision=current.servers["weather"].revision,
        tool="second",
    ))

    assert [call[0] for call in broker.calls[-3:]] == ["status", "hydrate", "disable-tool"]
    hydrate = broker.calls[-2][2]
    assert hydrate["source"]["reference"] == IMAGE
    assert hydrate["configuration"]["network"] == "bridge"
    assert hydrate["tools"] == ["second"]


def test_list_sanitizes_unknown_mount_types_and_unhashable_values(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())

    class WeirdBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation != "observe":
                return super().action(operation, server_id, data)
            return {
                "dockerObservation": "running",
                "mcpConnectivity": "connected",
                "tools": ["ok"],
                "effectiveConfiguration": {
                    "network": "bridge",
                    "mounts": [
                        {"type": "overlay", "destination": "/host/etc", "readWrite": False},
                        {"type": "bind", "destination": "/host/secret", "readWrite": True},
                        {"type": ["weird"], "destination": "/host/list", "readWrite": True},
                        {"type": None, "destination": "/host/null", "readWrite": True},
                        {"destination": "/host/missing-type", "readWrite": True},
                        {"type": "bind", "destination": 12345, "readWrite": True},
                        {"type": "bind", "destination": "/host/string-readwrite", "readWrite": "yes"},
                    ],
                },
            }

    domain = DockerMcpService(WebUISettingsConfig(path), WeirdBroker())
    config = load_config(path)
    config.tools.mcp_docker.servers["alpha"] = DockerServer(
        server_id="alpha",
        source={"type": "local-image", "reference": IMAGE},
        state="running",
    )
    config.tools.mcp_docker.configurations["alpha"] = {}
    save_config(config, path)

    result = domain.list()
    mounts = result["servers"]["alpha"]["effectiveConfiguration"]["mounts"]
    assert mounts == [{"type": "bind", "destination": "/host/secret", "readWrite": True}]


def test_list_reports_broker_rejection_when_observation_fails(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    config = load_config(path)
    config.tools.mcp_docker.servers["alpha"] = DockerServer(
        server_id="alpha",
        source={"type": "local-image", "reference": IMAGE},
        state="running",
    )
    config.tools.mcp_docker.configurations["alpha"] = {}
    save_config(config, path)

    class BrokenBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation == "health":
                return super().action(operation, server_id, data)
            raise broker_module.BrokerError("container inspection unavailable", 503)

    domain = DockerMcpService(WebUISettingsConfig(path), BrokenBroker())
    result = domain.list()
    observed = result["servers"]["alpha"]
    assert observed["dockerObservation"] == "unknown"
    assert observed["mcpConnectivity"] == "unknown"
    assert observed["observationError"] == "Docker MCP broker rejected the observation request."
    assert observed["tools"] == []


def test_broker_health_is_visible_with_empty_registry_and_not_used_to_spawn(tmp_path: Path) -> None:
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(tmp_path / "config.json"), broker)
    result = domain.list()
    assert result["brokerStatus"] == {"status": "ready"}
    assert broker.calls == [("health", "broker", {})]


@pytest.mark.asyncio
async def test_managed_server_is_loaded_when_token_returns_after_gateway_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "config.json"
    config = load_config(path)
    config.tools.mcp_docker.servers["weather"] = DockerServer(
        server_id="weather", source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["forecast"],
    )
    config.tools.mcp_docker.configurations["weather"] = {}
    save_config(config, path)
    token_available = False
    reconciled: list[str] = []

    def token(_client: BrokerClient) -> str:
        if not token_available:
            raise BrokerUnavailableError("token unavailable", reason="token-missing")
        return "t" * 64

    def action(_client: BrokerClient, operation: str, server_id: str, _data: dict) -> dict:
        if operation == "reconcile":
            reconciled.append(server_id)
            return {"running": True, "tools": ["forecast"]}
        raise AssertionError(operation)

    async def no_connection(_servers: object, _registry: object, **_kwargs: object) -> dict:
        return {}

    monkeypatch.setattr(BrokerClient, "token", token)
    monkeypatch.setattr(BrokerClient, "action", action)
    monkeypatch.setattr(mcp_module, "connect_mcp_servers", no_connection)
    provider = MCPProvider.from_config(load_config(path), ToolRegistry(),
                                       server_loader=lambda: _configured_servers(load_config(path)))
    assert provider.configured_server_names == set()
    await provider.connect()
    assert reconciled == []

    token_available = True
    await provider.connect()
    assert provider.configured_server_names == {"percival_docker_weather"}
    assert reconciled == ["weather"]


@pytest.mark.asyncio
async def test_managed_retry_does_not_restart_deliberately_stopped_persistent_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "config.json"
    config = load_config(path)
    config.tools.mcp_docker.servers["weather"] = DockerServer(
        server_id="weather", source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["forecast"],
    )
    config.tools.mcp_docker.configurations["weather"] = DockerHostConfig(persistent=True)
    save_config(config, path)
    monkeypatch.setattr(BrokerClient, "token", lambda _client: "t" * 64)
    monkeypatch.setattr(BrokerClient, "action", lambda *_args: pytest.fail("stopped server reconciled"))
    provider = MCPProvider.from_config(load_config(path), ToolRegistry())
    config.tools.mcp_docker.servers["weather"].state = "stopped-persistent"
    save_config(config, path)

    assert await asyncio.to_thread(provider._reconcile_managed, {"percival_docker_weather"}) == set()


@pytest.mark.asyncio
async def test_managed_retry_recovers_existing_stopped_container_after_broker_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "config.json"
    config = load_config(path)
    config.tools.mcp_docker.servers["weather"] = DockerServer(
        server_id="weather", source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["forecast"],
    )
    config.tools.mcp_docker.configurations["weather"] = DockerHostConfig(mounts=[])
    save_config(config, path)
    monkeypatch.setattr(BrokerClient, "token", lambda _client: "t" * 64)
    provider = MCPProvider.from_config(config, ToolRegistry())
    running = False
    started: list[str] = []

    class NoBinds:
        def docker_args(self, mounts: list[str] | None, app_mounts: list | None = None) -> list[str]:
            assert mounts == []
            assert app_mounts == []
            return []

    def inspect(_server_id: str) -> dict:
        return {
            "Image": IMAGE, "State": {"Running": running},
            "Config": {"Labels": {"percival.mcp-docker.server-id": "weather",
                                  "percival.mcp-docker.owner": "percival",
                                  "percival.mcp-docker.managed-by": "percival-broker", "percival.mcp-docker.instance-id": "123e4567-e89b-42d3-a456-426614174000"}, "Env": []},
            "HostConfig": {"NetworkMode": "none", "CapDrop": ["ALL"],
                           "SecurityOpt": ["no-new-privileges"], "Init": True,
                           "Memory": 1024 * 1024 * 1024,
                           "MemorySwap": 1024 * 1024 * 1024,
                           "Mounts": None, "Tmpfs": None},
        }

    def docker(*args: str) -> str:
        nonlocal running
        if args[:2] == ("image", "inspect"):
            return IMAGE
        assert args == ("start", "percival-mcp-weather")
        started.append(args[1])
        running = True
        return ""

    monkeypatch.setattr(BrokerClient, "action", lambda _client, op, sid, data: broker_module.action(op, sid, data))
    monkeypatch.setattr(broker_module, "_STORE", {})
    monkeypatch.setattr(broker_module, "ready", lambda: NoBinds())
    monkeypatch.setattr(broker_module, "_inspect", inspect)
    monkeypatch.setattr(broker_module, "docker", docker)
    monkeypatch.setattr(broker_module, "_discover", lambda _server: ["forecast"])

    assert await asyncio.to_thread(provider._reconcile_managed, {"percival_docker_weather"}) == {"percival_docker_weather"}
    assert started == ["percival-mcp-weather"]
    assert broker_module._STORE["weather"].tools == ["forecast"]


def test_preparing_transition_is_reconciled_to_persisted_config(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload(
        "weather", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={"persistent": True},
    ))
    config = load_config(path)
    section = config.tools.mcp_docker
    server = section.servers["weather"]
    host = section.configurations["weather"]
    journal = {
        "schemaVersion": 1,
        "server_id": "weather",
        "action": "configure",
        "state": "preparing",
        "base_revision": section.revision,
        "correlation_id": "f" * 32,
        "before": {
            "server": server.model_dump(mode="json", by_alias=True),
            "configuration": host.model_dump(mode="json", by_alias=True),
        },
    }
    domain._write_transition("weather", journal)

    result = domain.list()

    transition = json.loads((tmp_path / "mcp-docker" / "transitions" / "weather.json").read_text())
    assert transition["state"] == "committed"
    assert transition["recovery"] == "rolled-back-to-config"
    recovery_call = next(call for call in reversed(broker.calls) if call[0] == "recover")
    assert recovery_call[2]["running"] is True
    assert result["pendingTransitions"] == []
    assert stat.S_IMODE((tmp_path / "mcp-docker" / "transitions" / "weather.json").stat().st_mode) == 0o600


def test_unresolved_transition_blocks_further_mutations(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload(
        "weather", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={},
    ))
    broker.fail = True
    domain._write_transition("weather", {
        "schemaVersion": 1,
        "server_id": "weather",
        "action": "configure",
        "state": "preparing",
        "base_revision": 99,
        "correlation_id": "e" * 32,
        "before": None,
    })

    with pytest.raises(DomainError) as error:
        domain.act("restart", payload("weather", 1, expected_server_revision=1))
    assert error.value.status == 503


def test_broker_rejection_during_transition_recovery_is_surfaced_as_pending(tmp_path: Path) -> None:
    class RejectingRecoveryBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation == "recover":
                raise BrokerRejectedError(400, "invalid broker state")
            return super().action(operation, server_id, data)

    path = tmp_path / "config.json"
    broker = RejectingRecoveryBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload(
        "weather", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={},
    ))
    section = domain.config.load().tools.mcp_docker
    server = section.servers["weather"]
    host = section.configurations["weather"]
    domain._write_transition("weather", {
        "schemaVersion": 1,
        "server_id": "weather",
        "action": "configure",
        "state": "preparing",
        "base_revision": section.revision,
        "correlation_id": "a" * 32,
        "before": {
            "server": server.model_dump(mode="json", by_alias=True),
            "configuration": host.model_dump(mode="json", by_alias=True),
        },
    })

    pending = domain.recover_pending()

    assert pending == [{"server_id": "weather", "state": "preparing"}]
    transition = json.loads((tmp_path / "mcp-docker" / "transitions" / "weather.json").read_text())
    assert transition["state"] == "preparing"


def test_recovery_finishes_exclusion_after_config_commit(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    broker = FakeBroker()
    domain = DockerMcpService(WebUISettingsConfig(path), broker)
    domain.act("install", payload(
        "weather", 0,
        source={"type": "local-image", "reference": IMAGE},
        configuration={},
    ))
    current = domain.config.load().tools.mcp_docker
    domain.act("exclude", payload(
        "weather", current.revision, expected_server_revision=current.servers["weather"].revision,
        expected_confirmation="weather",
    ))
    revision = domain.config.load().tools.mcp_docker.revision
    domain._write_transition("weather", {
        "schemaVersion": 1,
        "server_id": "weather",
        "action": "exclude",
        "state": "preparing",
        "base_revision": revision - 1,
        "correlation_id": "c" * 32,
        "before": {"server": {}, "configuration": {}},
    })

    snapshot = domain.list()

    journal = json.loads((tmp_path / "mcp-docker" / "transitions" / "weather.json").read_text())
    assert journal["recovery"] == "committed-exclude"
    assert snapshot["servers"] == {}
    assert [call[0] for call in broker.calls[-2:]] == ["exclude", "health"]


def test_competing_writers_and_separate_operator_password(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    stale = load_config(path)
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())
    request = payload("alpha", 0, source={"type": "local-image", "reference": IMAGE}, configuration={})
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: _outcome(domain, request), range(2)))
    assert sorted(results) == ["committed", "conflict"]
    with pytest.raises(ValueError, match="CAS conflict"):
        save_config(stale, path)
    assert "alpha" in load_config(path).tools.mcp_docker.servers
    credential = AccessCredential(tmp_path)
    credential.set_password("first crimson lantern river 2026")
    assert credential.verify("first crimson lantern river 2026")
    with pytest.raises(AccessCredentialError):
        credential.set_password("scarlet meadow orbit 2026")
    credential.set_password(
        "second cobalt garden orbit 2026",
        current_password="first crimson lantern river 2026",
    )
    assert credential.verify("second cobalt garden orbit 2026")
    assert not credential.verify("first crimson lantern river 2026")
    assert stat.S_IMODE(credential.path.stat().st_mode) == 0o600
    assert "password" not in credential.path.read_text()


def test_managed_server_mapping_and_wrapper_rechecks_gate(tmp_path: Path) -> None:
    config = Config()
    path = tmp_path / "config.json"
    config.bind_source_path(path)
    server_id = "weather"
    config.tools.mcp_docker.servers[server_id] = DockerServer(
        server_id=server_id,
        source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["forecast", "time"], tools_disabled=["time"],
    )
    config.tools.mcp_docker.configurations[server_id] = {}
    config.tools.mcp_servers["generic"] = MCPServerConfig(type="stdio", command="generic")
    token_path = tmp_path / "mcp-docker" / "broker-token"
    token_path.parent.mkdir(mode=0o700)
    token_path.write_text("t" * 64)
    token_path.chmod(0o600)
    servers = _configured_servers(config)
    managed_name = "percival_docker_weather"
    assert managed_name in servers and "generic" in servers
    assert servers[managed_name].enabled_tools == ["forecast"]
    assert servers[managed_name].allow_resources_prompts is True
    assert servers[managed_name].headers["Authorization"] == "Bearer " + "t" * 64

    config.tools.mcp_docker.servers["deep-research"] = DockerServer(
        server_id="deep-research",
        source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["research_deep"],
    )
    config.tools.mcp_docker.configurations["deep-research"] = {}
    deep_research = _configured_servers(config)["percival_docker_deep-research"]
    assert deep_research.tool_timeout == 180
    assert (
        servers[managed_name].tool_timeout
        == MCPServerConfig().tool_timeout
    )

    allowed = True

    class Session:
        calls = 0

        async def call_tool(self, _name: str, *, arguments: dict) -> object:
            self.calls += 1
            from mcp.types import TextContent
            return type("Result", (), {"content": [TextContent(type="text", text="ok")], "isError": False})()

    session = Session()
    wrapper = MCPToolWrapper(session, managed_name, type("ToolDef", (), {
        "name": "forecast", "description": "", "inputSchema": {"type": "object", "properties": {}}
    })())
    wrapper.set_managed_gate(lambda: allowed)
    assert "ok" in asyncio.run(wrapper.execute())
    allowed = False
    denied = asyncio.run(wrapper.execute())
    assert getattr(denied, "is_error", False)
    assert session.calls == 1


def test_managed_wrapper_gate_rejects_disabled_tool_after_runtime_change(tmp_path: Path) -> None:
    """The per-call gate reads config on each invocation, so a disable-tool
    issued after wrapper registration takes effect without a reconnect."""
    config = Config()
    path = tmp_path / "config.json"
    config.bind_source_path(path)
    server_id = "weather"
    config.tools.mcp_docker.servers[server_id] = DockerServer(
        server_id=server_id,
        source={"type": "local-image", "reference": IMAGE},
        state="running", tools=["forecast", "time"], tools_disabled=[],
    )
    config.tools.mcp_docker.configurations[server_id] = {}
    token_path = tmp_path / "mcp-docker" / "broker-token"
    token_path.parent.mkdir(mode=0o700)
    token_path.write_text("t" * 64)
    token_path.chmod(0o600)
    save_config(config, path)

    expected_source = config.tools.mcp_docker.servers[server_id].source.reference
    config_path = path

    def permitted(raw_name: str = "forecast", source: str = expected_source) -> bool:
        section = load_config(config_path).tools.mcp_docker
        current = section.servers.get(server_id)
        return bool(
            _mcp_docker_transition_resolved(config_path, server_id)
            and current is not None
            and current.active
            and current.state == "running"
            and current.source.reference == source
            and raw_name in current.tools
            and raw_name not in current.tools_disabled
        )

    class Session:
        calls = 0

        async def call_tool(self, _name: str, *, arguments: dict) -> object:
            self.calls += 1
            from mcp.types import TextContent
            return type("Result", (), {"content": [TextContent(type="text", text="ok")], "isError": False})()

    wrapper = MCPToolWrapper(session=Session(), server_name="percival_docker_weather", tool_def=type(
        "ToolDef", (), {"name": "forecast", "description": "", "inputSchema": {"type": "object", "properties": {}}}
    )())
    wrapper.set_managed_gate(permitted)
    assert "ok" in asyncio.run(wrapper.execute())

    journal_path = path.parent / "mcp-docker" / "transitions" / f"{server_id}.json"
    journal_path.parent.mkdir(parents=True)
    journal_path.write_text(json.dumps({"server_id": server_id, "state": "preparing"}))
    denied_pending = asyncio.run(wrapper.execute())
    assert getattr(denied_pending, "is_error", False)
    journal_path.write_text(json.dumps({"server_id": server_id, "state": "committed"}))
    assert "ok" in asyncio.run(wrapper.execute())

    # Disable the tool in config; the next call must be rejected without
    # re-registering the wrapper, proving the gate reads the live config.
    updated = load_config(path)
    updated.tools.mcp_docker.servers[server_id].tools_disabled = ["forecast"]
    updated.tools.mcp_docker.revision += 1
    save_config(updated, path)
    denied = asyncio.run(wrapper.execute())
    assert getattr(denied, "is_error", False)


def _outcome(domain: DockerMcpService, request: dict) -> str:
    try:
        domain.act("install", request)
        return "committed"
    except DomainError as exc:
        assert exc.status == 409
        return "conflict"


def test_cas_refuses_save_when_disk_revision_is_ahead(tmp_path: Path) -> None:
    """A config object whose revision is behind the disk must not be allowed
    to overwrite the Docker MCP section."""
    path = tmp_path / "config.json"
    domain = DockerMcpService(WebUISettingsConfig(path), FakeBroker())
    domain.act("install", payload("alpha", 0, source={"type": "local-image", "reference": IMAGE}, configuration={}))
    disk = load_config(path)
    stale = load_config(path)
    stale.tools.mcp_docker.revision = disk.tools.mcp_docker.revision - 1
    assert stale.tools.mcp_docker.revision != disk.tools.mcp_docker.revision
    with pytest.raises(ValueError, match="CAS conflict"):
        save_config(stale, path)
    assert load_config(path).tools.mcp_docker.revision == disk.tools.mcp_docker.revision
    assert "alpha" in load_config(path).tools.mcp_docker.servers


def test_the_list_observes_every_server_concurrently(tmp_path: Path) -> None:
    """Six slow servers must not cost six times the observation latency."""
    path = tmp_path / "config.json"
    config = load_config(path)
    for index in range(6):
        server_id = f"server{index}"
        config.tools.mcp_docker.servers[server_id] = DockerServer(
            server_id=server_id,
            source={"type": "local-image", "reference": IMAGE},
            state="running",
        )
        config.tools.mcp_docker.configurations[server_id] = {}
    save_config(config, path)

    class SlowBroker(FakeBroker):
        def action(self, operation: str, server_id: str, data: dict) -> dict:
            if operation == "observe":
                time.sleep(0.3)
            return super().action(operation, server_id, data)

    domain = DockerMcpService(WebUISettingsConfig(path), SlowBroker())
    started = time.monotonic()
    result = domain.list()
    elapsed = time.monotonic() - started

    assert len(result["servers"]) == 6
    # One observation after the other would cost at least 1.8 s.
    assert elapsed < 1.2
