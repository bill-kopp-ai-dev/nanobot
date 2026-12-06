"""Socket-owning Docker MCP sidecar; no gateway config or shell execution.

Only typed endpoints are exposed on loopback. All Docker access occurs here;
the gateway container must not mount a socket or the Docker CLI.
"""

from __future__ import annotations

import argparse
import copy
import hmac
import http.server
import json
import os
import re
import select
import signal
import subprocess
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from pydantic import ValidationError

from nanobot.mcp_docker.acquisition_policy import AcquisitionPolicyError, load_acquisition_policy
from nanobot.mcp_docker.contracts import (
    SERVER_ID,
    DockerHostConfig,
    DockerImageSource,
    SpawnResources,
)
from nanobot.mcp_docker.mount_policy import MountPolicy
from nanobot.mcp_docker.resource_policy import (
    ResourcePolicyError,
    SpawnResourcePolicy,
    load_spawn_resource_policy,
)
from nanobot.product import CONTAINER_STATE_DIR

DOCKER = "/usr/bin/docker"
PROTOCOL = "2025-03-26"
ADMIN = frozenset({"install", "configure", "disable-tool", "enable-tool", "activate",
                   "deactivate", "update-image", "restart", "start", "stop", "exclude", "reconcile", "recover",
                   "hydrate", "status", "observe", "health", "acquire"})
MCP = frozenset({
    "initialize", "notifications/initialized", "notifications/cancelled", "tools/list", "tools/call",
    "resources/list", "resources/templates/list", "resources/read",
    "prompts/list", "prompts/get",
})
_MCP_SHORT_REQUEST_TIMEOUT_S = 18.0
_MCP_LONG_REQUEST_TIMEOUT_S = 150.0
_OBSERVATION_CACHE_TTL_S = 10.0
# An observation may never wait behind a tools/call, which holds the server
# lock for up to _MCP_LONG_REQUEST_TIMEOUT_S. The observation budget is what
# the gateway's list call spends per server before it serves a stale snapshot.
_OBSERVATION_LOCK_TIMEOUT_S = 10.0
_MCP_LONG_METHODS = frozenset({"tools/call", "resources/read"})
_URI_TEMPLATE_VARIABLE = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")
_STORE: dict[str, ManagedServer] = {}
_LOCK = threading.RLock()
_REQUEST_CONTEXT = threading.local()


@dataclass
class _MCPRequest:
    deadline: float
    cancelled: threading.Event = field(default_factory=threading.Event)


_REQUESTS: dict[tuple[str, str, str | int], _MCPRequest] = {}


@contextmanager
def _admit_mcp_request(server: ManagedServer, payload: dict[str, Any], session: str):
    """One bounded queue and one stdio writer per managed server."""
    request_id = payload.get("id")
    if type(request_id) not in (str, int):
        raise BrokerError("invalid MCP request ID", 400)
    key = (server.server_id, session, cast(str | int, request_id))
    # `initialize` is idempotent and has no side effect. Two concurrent
    # handshakes must both succeed instead of colliding on a request id that
    # the client counts from zero again on every reconnect.
    deduplicated = payload.get("method") != "initialize"
    timeout = (_MCP_LONG_REQUEST_TIMEOUT_S if payload.get("method") in _MCP_LONG_METHODS
               else _MCP_SHORT_REQUEST_TIMEOUT_S)
    request = _MCPRequest(time.monotonic() + timeout)
    with _LOCK:
        if deduplicated:
            if key in _REQUESTS:
                raise DuplicateRequestError()
            _REQUESTS[key] = request
    acquired = False
    try:
        while not acquired:
            if request.cancelled.is_set():
                raise BrokerError("MCP request cancelled", 409)
            remaining = request.deadline - time.monotonic()
            if remaining <= 0:
                raise BrokerError("MCP admission timed out", 503)
            acquired = server.lock.acquire(timeout=min(0.1, remaining))
        if server.transport_uncertain:
            raise BrokerError("MCP transport requires explicit manager restart", 503)
        _REQUEST_CONTEXT.request = request
        yield
    finally:
        _REQUEST_CONTEXT.request = None
        if acquired:
            server.lock.release()
        with _LOCK:
            _REQUESTS.pop(key, None)


class BrokerError(Exception):
    def __init__(self, message: str, status: int = 409):
        self.status = status
        super().__init__(message)


class ImageMissingError(BrokerError):
    """The referenced image is not present in the local Docker image cache."""

    def __init__(self) -> None:
        super().__init__("image missing locally", 409)


class DuplicateRequestError(BrokerError):
    """The same request id is already in flight for this session."""

    def __init__(self) -> None:
        super().__init__("MCP request already in flight", 409)


def docker(*args: str, timeout: int = 35) -> str:
    request = cast(_MCPRequest | None, getattr(_REQUEST_CONTEXT, "request", None))
    effective_timeout = float(timeout)
    if request is not None:
        effective_timeout = min(effective_timeout, request.deadline - time.monotonic())
        if effective_timeout <= 0:
            raise BrokerError("MCP request timed out", 503)
    try:
        result = subprocess.run([DOCKER, *args], text=True, capture_output=True,
                                timeout=effective_timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BrokerError("Docker CLI or daemon unavailable", 503) from exc
    if result.returncode:
        # Docker stderr may contain env or host paths. Never echo it to HTTP.
        diagnostic = result.stderr.lower()
        if any(marker in diagnostic for marker in ("no such object", "no such container", "no such image")):
            raise BrokerError("Docker object not found", 404)
        raise BrokerError(f"Docker operation failed ({result.returncode})", 503)
    return result.stdout.strip()


def _supported_docker_versions(versions: str, *, allow_engine29: bool) -> bool:
    parts = versions.split("|")
    if len(parts) != 2:
        return False
    client_supported = re.fullmatch(r"(?:27|29)\.[0-9]+\.[0-9]+", parts[0]) is not None
    server_27 = re.fullmatch(r"27\.[0-9]+\.[0-9]+", parts[1]) is not None
    server_29_fixture = allow_engine29 and re.fullmatch(r"29\.[0-9]+\.[0-9]+", parts[1]) is not None
    return client_supported and (server_27 or server_29_fixture)


def ready() -> MountPolicy:
    if os.environ.get("DOCKER_HOST", "unix:///var/run/docker.sock") not in {
        "unix:///var/run/docker.sock", "unix:///run/docker.sock",
    } or os.environ.get("DOCKER_BIN", DOCKER) != DOCKER:
        raise BrokerError("only the local Docker socket and /usr/bin/docker are supported", 503)
    versions = docker("version", "--format", "{{.Client.Version}}|{{.Server.Version}}")
    if not _supported_docker_versions(
        versions,
        allow_engine29=os.environ.get("PERCIVAL_DISPOSABLE_ENGINE29") == "1",
    ):
        raise BrokerError("Docker Client 27.x/29.x and Server 27.x required", 503)
    root = docker("info", "--format", "{{.DockerRootDir}}")
    options = docker("info", "--format", "{{json .SecurityOptions}}")
    try:
        security_options = json.loads(options)
    except ValueError as exc:
        raise BrokerError("invalid Docker info response", 503) from exc
    if not isinstance(security_options, list) or any("rootless" in str(option) for option in cast(list[object], security_options)):
        raise BrokerError("rootful Docker Engine required", 503)
    try:
        mountinfo = Path(os.environ["PERCIVAL_HOST_MOUNTINFO"]).read_text(encoding="utf-8")
        state_root = os.environ["PERCIVAL_STATE_HOST_PATH"]
        token_host = os.environ["PERCIVAL_TOKEN_HOST_PATH"]
        host_root = Path(os.environ["PERCIVAL_HOST_INVENTORY"])
        gateway_name = os.environ.get("PERCIVAL_GATEWAY_CONTAINER_NAME", "nanobot-gateway")
        gateway_data: object = json.loads(docker("inspect", gateway_name))
        if not isinstance(gateway_data, list) or len(cast(list[object], gateway_data)) != 1 or not isinstance(gateway_data[0], dict):
            raise ValueError("gateway container inspection unavailable")
        mounts: object = cast(dict[str, object], gateway_data[0]).get("Mounts")
        if not isinstance(mounts, list):
            raise ValueError("gateway state mount unavailable")
        sources = [cast(dict[str, object], m).get("Source") for m in cast(list[object], mounts)
                   if isinstance(m, dict) and cast(dict[str, object], m).get("Destination") == CONTAINER_STATE_DIR
                   and cast(dict[str, object], m).get("Type") == "bind"]
        if len(sources) != 1 or sources[0] != state_root:
            raise ValueError("gateway state mount does not match host inventory")
        return MountPolicy(mountinfo=mountinfo, host_root=host_root, docker_root=root,
                           state_root=state_root, token_path=token_host,
                           verified_state_path=state_root)
    except (KeyError, OSError, ValueError) as exc:
        raise BrokerError("host inventory or mandatory cover unavailable", 503) from exc


def image_reference(source: DockerImageSource) -> str:
    reference = source.reference
    try:
        raw = docker("image", "inspect", "--format",
                     "{{.Id}}|{{range .RepoDigests}}{{.}}|{{end}}", reference)
    except BrokerError as exc:
        if exc.status == 404:
            raise ImageMissingError() from exc
        raise
    parts = raw.split("|")
    if (not parts or (source.type == "local-image" and parts[0] != reference) or
        (source.type == "pinned-image" and reference not in parts[1:])):
        raise BrokerError("local image identity mismatch")
    return reference


def _acquire(reference_value: object, platform_value: object) -> dict[str, str]:
    if not isinstance(reference_value, str) or not isinstance(platform_value, str):
        raise BrokerError("invalid catalog acquisition request", 400)
    try:
        source = DockerImageSource(type="pinned-image", reference=reference_value)
        policy = load_acquisition_policy()
        policy.authorize(source.reference, platform_value)
    except (ValidationError, AcquisitionPolicyError) as exc:
        raise BrokerError("catalog acquisition rejected by broker policy", 403) from exc
    try:
        image_reference(source)
    except ImageMissingError:
        docker("pull", "--platform", platform_value, source.reference, timeout=300)
    image_reference(source)
    try:
        inspected = docker(
            "image", "inspect", "--format", "{{.Id}}|{{.Os}}/{{.Architecture}}", source.reference,
        )
    except BrokerError as exc:
        raise BrokerError("acquired image could not be inspected", 503) from exc
    image_id, separator, actual_platform = inspected.partition("|")
    if not separator or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id) or actual_platform != platform_value:
        raise BrokerError("acquired image platform or identity did not match policy", 503)
    return {"repositoryDigest": source.reference, "imageId": image_id, "platform": actual_platform}


def _name(server_id: str) -> str:
    return "percival-mcp-" + server_id


def _owned_labels(server_id: str, labels: dict[str, object]) -> bool:
    """Full ownership predicate: owner, manager, server id and instance id."""
    instance_id = labels.get("percival.mcp-docker.instance-id")
    try:
        valid_instance_id = isinstance(instance_id, str) and str(uuid.UUID(instance_id)) == instance_id
    except ValueError:
        valid_instance_id = False
    return (
        labels.get("percival.mcp-docker.owner") == "percival"
        and labels.get("percival.mcp-docker.managed-by") == "percival-broker"
        and labels.get("percival.mcp-docker.server-id") == server_id
        and valid_instance_id
    )


def _inspect(server_id: str) -> dict[str, Any] | None:
    try:
        data: object = json.loads(docker("inspect", _name(server_id)))
    except BrokerError as exc:
        if exc.status == 404:
            return None
        raise
    if not isinstance(data, list) or len(cast(list[object], data)) != 1 or not isinstance(data[0], dict):
        raise BrokerError("invalid container inspection")
    container = cast(dict[str, Any], data[0])
    config = container.get("Config")
    labels: object = cast(dict[str, object], config).get("Labels", {}) if isinstance(config, dict) else {}
    if not isinstance(labels, dict):
        raise BrokerError("container name owned by another application")
    if not _owned_labels(server_id, cast(dict[str, object], labels)):
        raise BrokerError("container name owned by another application")
    return container


def _running(server_id: str) -> bool:
    container = _inspect(server_id)
    state = container.get("State") if container else None
    return bool(isinstance(state, dict) and cast(dict[str, object], state).get("Running") is True)


def _validate_mcp_response_id(request: dict[str, Any], response: dict[str, Any]) -> None:
    if "id" in request and response.get("id") != request["id"]:
        raise BrokerError("MCP response ID mismatch", 503)


def _remove(server_id: str) -> None:
    if _inspect(server_id) is not None:
        docker("rm", "-f", _name(server_id))  # never -v


def _resolved_env(host: DockerHostConfig) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, entry in sorted(host.env.items()):
        value = entry.value
        if entry.kind == "reference":
            value = os.environ.get(value[2:-1], "")
            if not value:
                raise BrokerError("broker environment reference missing")
        result[key] = value
    return result


def _resource_policy() -> SpawnResourcePolicy:
    """Read the broker-owned ceiling every spawned MCP container must respect."""
    try:
        return load_spawn_resource_policy()
    except ResourcePolicyError as exc:
        raise BrokerError("broker resource policy is invalid", 503) from exc


def _host_cpus() -> int:
    raw = docker("info", "--format", "{{.NCPU}}")
    try:
        cpus = int(raw)
    except ValueError as exc:
        raise BrokerError("Docker host CPU count unavailable", 503) from exc
    if cpus < 1:
        raise BrokerError("Docker host CPU count is invalid", 503)
    return cpus


def _resolved_limits(server: ManagedServer, policy: SpawnResourcePolicy) -> SpawnResources:
    """Resolve the limits a spawned MCP container may use.

    The broker ceiling always applies. A manifest-declared profile may only
    narrow it, so catalog metadata never widens a container's allowance.
    """
    declared = server.resource_limits
    host_cpus = _host_cpus() if declared is not None and declared.cpus is not None else 0
    try:
        return policy.effective(declared, host_cpus=host_cpus)
    except ResourcePolicyError as exc:
        raise BrokerError("MCP resource profile rejected by broker policy", 400) from exc


def _container_limits(container: dict[str, Any] | None) -> SpawnResources | None:
    """Read the limits a container was actually created with.

    The container's own host configuration is the record of the policy it was
    created under. A container without a memory bound predates the ceiling and
    reports no limits, so the next spawn recreates it under the current one.
    """
    if container is None:
        return None
    host_config = container.get("HostConfig")
    if not isinstance(host_config, dict):
        return None
    values = cast(dict[str, object], host_config)
    memory = values.get("Memory")
    if not isinstance(memory, int) or memory < 1:
        return None
    nano_cpus = values.get("NanoCpus")
    cpus = nano_cpus / 1_000_000_000 if isinstance(nano_cpus, int) and nano_cpus > 0 else None
    return SpawnResources(memory_mb=memory // (1024 * 1024), cpus=cpus)


def _spawn(server: ManagedServer) -> None:
    policy = ready()  # re-read host mounts/data-root before every new container
    resource_policy = _resource_policy()
    limits = _resolved_limits(server, resource_policy)
    reference = image_reference(server.source)
    instance_id = str(uuid.uuid4())
    args = ["run", "-d", "-i", "--pull=never", "--init", "--name", _name(server.server_id),
            "--label", f"percival.mcp-docker.server-id={server.server_id}",
            "--label", "percival.mcp-docker.owner=percival",
            "--label", "percival.mcp-docker.managed-by=percival-broker",
            "--label", f"percival.mcp-docker.instance-id={instance_id}",
            f"--network={server.host.network}", "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            *resource_policy.docker_args(limits),
            *policy.docker_args(server.host.mounts, server.host.app_mounts)]
    for key, value in _resolved_env(server.host).items():
        args += ["-e", f"{key}={value}"]
    docker(*args, reference)
    if not _running(server.server_id):
        raise BrokerError("MCP container exited during startup")
    # Verify the daemon honored the network, the zero-bind mode and required covers.
    container = _inspect(server.server_id)
    if container is None:
        raise BrokerError("container unavailable after spawn")
    host_config = container.get("HostConfig")
    expected_network = server.host.network
    actual_network = cast(dict[str, object], host_config).get("NetworkMode") if isinstance(host_config, dict) else None
    if actual_network != expected_network:
        raise BrokerError("container network policy mismatch")
    if not isinstance(host_config, dict) or cast(dict[str, object], host_config).get("Init") is not True:
        raise BrokerError("container init policy mismatch")
    # Verify the daemon honored the resource ceiling, so a container can never
    # run wider than the policy the broker asked for.
    memory_bytes = limits.memory_mb * 1024 * 1024
    host_values = cast(dict[str, object], host_config)
    if (host_values.get("Memory") != memory_bytes or
        host_values.get("MemorySwap") != memory_bytes):
        raise BrokerError("container resource limit mismatch")
    if limits.cpus is not None and host_values.get("NanoCpus") != int(limits.cpus * 1_000_000_000):
        raise BrokerError("container resource limit mismatch")
    if server.host.mounts == []:
        actual_mounts = container.get("Mounts")
        if not isinstance(actual_mounts, list) or any(
            isinstance(item, dict) and cast(dict[str, object], item).get("Type") == "bind"
            for item in cast(list[object], actual_mounts)
        ):
            raise BrokerError("minimum host access has unexpected binds")
    tmpfs = cast(dict[str, object], host_config).get("Tmpfs")
    plan = policy.docker_args(server.host.mounts, server.host.app_mounts)
    required_covers = [plan[i + 1].split(":", 1)[0]
                       for i, token in enumerate(plan[:-1]) if token == "--tmpfs"]
    if required_covers and (not isinstance(tmpfs, dict) or not all(
        cover in cast(dict[str, object], tmpfs) for cover in required_covers
    )):
        raise BrokerError("mandatory Docker covers not present")
    server.transport_uncertain = False


def _start_stopped(server: ManagedServer, container: dict[str, Any]) -> None:
    """Resume only an owned container that still matches the current host policy.

    Retain its writable layer (notably for persistent servers). An obsolete
    image, bind, cover or env requires an explicit, reviewed reconfiguration.
    """
    policy = ready()
    resource_policy = _resource_policy()
    reference = image_reference(server.source)
    image_id = docker("image", "inspect", "--format", "{{.Id}}", reference)
    raw_config: object = container.get("Config")
    raw_host_config: object = container.get("HostConfig")
    if not isinstance(raw_config, dict) or not isinstance(raw_host_config, dict):
        raise BrokerError("stopped MCP container configuration unavailable")
    config = cast(dict[str, object], raw_config)
    host_config = cast(dict[str, object], raw_host_config)
    raw_labels: object = config.get("Labels")
    labels = cast(dict[str, object], raw_labels) if isinstance(raw_labels, dict) else {}
    raw_security_options: object = host_config.get("SecurityOpt")
    if (container.get("Image") != image_id or
        not _owned_labels(server.server_id, labels) or
        host_config.get("NetworkMode") != server.host.network or
        host_config.get("CapDrop") != ["ALL"] or
        host_config.get("Init") is not True or
        not isinstance(raw_security_options, list) or
        "no-new-privileges" not in cast(list[object], raw_security_options) or
        host_config.get("Privileged") is True):
        raise BrokerError("stopped MCP container configuration mismatch")

    # A container created without a bound predates the resource ceiling and
    # must not be resumed unbounded. Refusing here sends it through an
    # explicit reconfigure or image update, which recreates it under policy.
    recorded_limits = _container_limits(container)
    if recorded_limits is None or recorded_limits.memory_mb > resource_policy.memory_limit_mb:
        raise BrokerError("stopped MCP container resource limit mismatch")

    plan = policy.docker_args(server.host.mounts, server.host.app_mounts)
    expected_mounts = sorted(plan[index + 1] for index, arg in enumerate(plan[:-1]) if arg == "--mount")
    raw_mounts = host_config.get("Mounts")
    if raw_mounts is None and not expected_mounts:
        raw_mounts = []  # Docker reports null when no explicit mounts were configured.
    if not isinstance(raw_mounts, list) or host_config.get("Binds") or host_config.get("VolumesFrom"):
        raise BrokerError("stopped MCP container mount policy mismatch")
    mounts: list[str] = []
    for raw in cast(list[object], raw_mounts):
        if not isinstance(raw, dict):
            raise BrokerError("stopped MCP container mount policy mismatch")
        mount = cast(dict[str, object], raw)
        options = mount.get("BindOptions")
        read_only = mount.get("ReadOnly")
        if (mount.get("Type") != "bind" or (read_only is not None and type(read_only) is not bool) or
            not isinstance(mount.get("Source"), str) or not isinstance(mount.get("Target"), str) or
            not isinstance(options, dict) or cast(dict[str, object], options).get("NonRecursive") is not True):
            raise BrokerError("stopped MCP container mount policy mismatch")
        readonly_option = ",readonly" if read_only is True else ""
        mounts.append(
            f"type=bind,src={mount['Source']},dst={mount['Target']},bind-recursive=disabled{readonly_option}"
        )
    covers = dict(plan[index + 1].split(":", 1) for index, arg in enumerate(plan[:-1]) if arg == "--tmpfs")
    tmpfs = host_config.get("Tmpfs")
    if sorted(mounts) != expected_mounts or (tmpfs if tmpfs is not None else {}) != covers:
        raise BrokerError("stopped MCP container mount policy mismatch")

    env = config.get("Env")
    if not isinstance(env, list) or any(not isinstance(item, str) for item in cast(list[object], env)):
        raise BrokerError("stopped MCP container environment mismatch")
    current_env = dict(item.split("=", 1) for item in cast(list[str], env) if "=" in item)
    if any(current_env.get(key) != value for key, value in _resolved_env(server.host).items()):
        raise BrokerError("stopped MCP container environment mismatch")
    docker("start", _name(server.server_id))
    if not _running(server.server_id):
        raise BrokerError("MCP container did not start", 503)


def _exchange_with_handshake(
    server_id: str, request: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    method = request.get("method")
    timeout_s = (
        _MCP_LONG_REQUEST_TIMEOUT_S
        if method in _MCP_LONG_METHODS
        else _MCP_SHORT_REQUEST_TIMEOUT_S
    )
    context = cast(_MCPRequest | None, getattr(_REQUEST_CONTEXT, "request", None))
    deadline = context.deadline if context is not None else time.monotonic() + timeout_s
    if not _running(server_id):
        raise BrokerError("server not running")
    proc = subprocess.Popen([DOCKER, "attach", "--sig-proxy=false", _name(server_id)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, bufsize=1)
    response_buffer = bytearray()
    pending: dict[str, Any] | None = None

    def write(message: dict[str, Any]) -> None:
        if proc.stdin is None or proc.stdout is None:
            raise BrokerError("MCP transport unavailable")
        proc.stdin.write(json.dumps(message, separators=(",", ":")) + "\n")
        proc.stdin.flush()

    def receive(message: dict[str, Any], until: float, *, cancellable: bool = True) -> dict[str, Any]:
        assert proc.stdout is not None
        while True:
            if cancellable and context is not None and context.cancelled.is_set():
                raise BrokerError("MCP request cancelled", 409)
            remaining_s = until - time.monotonic()
            if remaining_s <= 0:
                raise BrokerError("MCP response timed out", 503)
            if b"\n" in response_buffer:
                raw, _, remainder = response_buffer.partition(b"\n")
                response_buffer[:] = remainder
                data: object = json.loads(raw.decode("utf-8"))
                if not isinstance(data, dict):
                    raise BrokerError("MCP response malformed")
                response = cast(dict[str, Any], data)
                if "id" not in response and isinstance(response.get("method"), str):
                    if response["method"].startswith("notifications/"):
                        continue  # progress is not the response to this request
                _validate_mcp_response_id(message, response)
                return response
            poll_s = min(0.1, remaining_s) if context is not None else remaining_s
            readable, _, _ = select.select([proc.stdout], [], [], poll_s)
            if not readable:
                if context is not None:
                    continue
                raise BrokerError("MCP response timed out", 503)
            chunk = os.read(proc.stdout.fileno(), 65536)
            if not chunk:
                raise BrokerError("MCP server closed transport", 503)
            response_buffer.extend(chunk)
            if len(response_buffer) > 16 * 1024 * 1024:
                raise BrokerError("MCP response too large", 503)

    def send(message: dict[str, Any]) -> dict[str, Any]:
        nonlocal pending
        pending = message
        write(message)
        response = receive(message, deadline)
        pending = None
        return response

    try:
        handshake_id = f"init-{uuid.uuid4().hex}" if context is not None else -1
        handshake = send({"jsonrpc": "2.0", "id": handshake_id, "method": "initialize", "params": {
            "protocolVersion": PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "percival-broker", "version": "0.1"},
        }})
        if "result" not in handshake:
            raise BrokerError("MCP initialize failed")
        assert proc.stdin is not None
        proc.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        proc.stdin.flush()
        response = (
            {"jsonrpc": "2.0", "id": request.get("id"), "result": handshake["result"]}
            if request["method"] == "initialize" else send({
                **request, "id": f"call-{uuid.uuid4().hex}" if context is not None else request.get("id"),
            })
        )
        response["id"] = request.get("id")
        return handshake, response
    except (OSError, ValueError) as exc:
        raise BrokerError("MCP transport failed", 503) from exc
    finally:
        if pending is not None and pending.get("method") in _MCP_LONG_METHODS:
            # A detached Docker CLI is not a cancelled MCP request. Send the
            # protocol cancellation and consume its terminal response before
            # another request can acquire the server lock.
            try:
                write({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {
                    "requestId": pending["id"], "reason": "Percival request ended",
                }})
                receive(pending, time.monotonic() + 5, cancellable=False)
            except (BrokerError, OSError, ValueError):
                with _LOCK:
                    server = _STORE.get(server_id)
                    if server is not None:
                        server.transport_uncertain = True
        if proc.stdin and not proc.stdin.closed:
            try:
                proc.stdin.close()
            except OSError:
                pass
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            # The attach did not end. The transport is then uncertain and the
            # server needs an explicit manager restart; the original failure
            # must not be masked by this one.
            with _LOCK:
                server = _STORE.get(server_id)
                if server is not None:
                    server.transport_uncertain = True


def _exchange(server_id: str, request: dict[str, Any]) -> dict[str, Any]:
    _handshake, response = _exchange_with_handshake(server_id, request)
    return response


def _discover(server_id: str) -> list[str]:
    with _LOCK:
        server = _STORE.get(server_id)
    if server is None:
        return _discover_unlocked(server_id)
    with server.lock:
        return _discover_unlocked(server_id)


def _collect_tools(server_id: str, first: dict[str, Any]) -> list[str]:
    """Collect every tools/list page; a server may paginate its catalogue."""
    names: list[str] = []
    response = first
    cursor: str | None = None
    seen_cursors: set[str] = set()
    while True:
        result = response.get("result")
        tools: object = cast(dict[str, object], result).get("tools") if isinstance(result, dict) else None
        if not isinstance(tools, list) or any(
            not isinstance(item, dict)
            or not isinstance(cast(dict[str, object], item).get("name"), str)
            for item in cast(list[object], tools)
        ):
            raise BrokerError("MCP tools/list returned no valid tools")
        names.extend(str(cast(dict[str, object], item)["name"]) for item in cast(list[object], tools))
        next_cursor = cast(dict[str, object], result).get("nextCursor") if isinstance(result, dict) else None
        if next_cursor is None:
            break
        if not isinstance(next_cursor, str) or next_cursor in seen_cursors:
            raise BrokerError("MCP tools/list returned an invalid pagination cursor")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
        response = _exchange(server_id, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {"cursor": cursor},
        })
    if not names:
        raise BrokerError("MCP tools/list returned no valid tools")
    return names


def _discover_unlocked(server_id: str) -> list[str]:
    handshake, response = _exchange_with_handshake(server_id, {
        "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {},
    })
    handshake_result = handshake.get("result")
    capabilities = (
        cast(dict[str, object], handshake_result).get("capabilities")
        if isinstance(handshake_result, dict) else None
    )
    capability_map = cast(dict[str, object], capabilities) if isinstance(capabilities, dict) else {}
    supports_resources = isinstance(capability_map.get("resources"), dict)
    supports_prompts = isinstance(capability_map.get("prompts"), dict)
    names = _collect_tools(server_id, response)
    with _LOCK:
        server = _STORE.get(server_id)
    if server is not None:
        server.resources_supported = supports_resources
        server.prompts_supported = supports_prompts
        server.resources = (
            _discover_collection(server_id, "resources/list", "resources", "uri")
            if supports_resources else []
        )
        server.resource_templates = (
            _discover_collection(
                server_id,
                "resources/templates/list",
                "resourceTemplates",
                "uriTemplate",
            )
            if supports_resources else []
        )
        server.prompts = (
            _discover_collection(server_id, "prompts/list", "prompts", "name")
            if supports_prompts else []
        )
    return names


def _discover_collection(server_id: str, method: str, field: str, name_field: str) -> list[str]:
    values: list[str] = []
    cursor: str | None = None
    seen_cursors: set[str] = set()
    while True:
        params = {"cursor": cursor} if cursor is not None else {}
        response = _exchange(server_id, {
            "jsonrpc": "2.0", "id": 3, "method": method, "params": params,
        })
        result = response.get("result")
        if not isinstance(result, dict):
            break  # The server does not implement this optional MCP capability.
        entries = cast(dict[str, object], result).get(field)
        if not isinstance(entries, list):
            break  # The server does not implement this optional MCP capability.
        for entry in cast(list[object], entries):
            if isinstance(entry, dict):
                name = cast(dict[str, object], entry).get(name_field)
                if isinstance(name, str) and name:
                    values.append(name)
        next_cursor = cast(dict[str, object], result).get("nextCursor")
        if next_cursor is None:
            break
        if not isinstance(next_cursor, str) or next_cursor in seen_cursors:
            raise BrokerError(f"MCP {method} returned an invalid pagination cursor")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    return values


def _uri_matches_template(uri: str, template: str) -> bool:
    """Match a discovered URI template with simple named path variables."""
    matches = list(_URI_TEMPLATE_VARIABLE.finditer(template))
    if not matches:
        return False
    cursor = 0
    pattern_parts: list[str] = []
    for match in matches:
        literal = template[cursor:match.start()]
        if "{" in literal or "}" in literal:
            return False
        pattern_parts.extend((re.escape(literal), r"[^/]+"))
        cursor = match.end()
    suffix = template[cursor:]
    if "{" in suffix or "}" in suffix:
        return False
    pattern_parts.append(re.escape(suffix))
    return re.fullmatch("".join(pattern_parts), uri) is not None


def _observation(
    docker_state: str,
    mcp_state: str,
    *,
    tools: list[str] | None = None,
    effective: dict[str, object] | None = None,
) -> dict[str, Any]:
    """Build one observation snapshot, stamped with the instant it was taken."""
    result: dict[str, Any] = {
        "dockerObservation": docker_state,
        "mcpConnectivity": mcp_state,
        "tools": tools if tools is not None else [],
        "observedAt": datetime.now(UTC).isoformat(),
        "observationStale": False,
    }
    if effective is not None:
        result["effectiveConfiguration"] = effective
    return result


def _stale_observation(server: ManagedServer) -> dict[str, Any]:
    """Serve the last known snapshot, explicitly marked as no longer current."""
    cached = server.observation_cache
    if cached is None:
        stale: dict[str, Any] = _observation("unknown", "unknown")
        stale["observationStale"] = True
        stale["observationError"] = "observation budget exhausted before the server was observable"
        return stale
    result = copy.deepcopy(cached)
    result["observationStale"] = True
    return result


def _observe(server_id: str, data: dict[str, Any]) -> dict[str, Any]:
    """Read Docker and MCP state without changing the container or broker registry."""
    try:
        source = DockerImageSource.model_validate(data["source"])
    except (KeyError, ValidationError) as exc:
        raise BrokerError("invalid observation source", 400) from exc
    with _LOCK:
        server = _STORE.get(server_id)
    if server is None or server.source != source:
        return _observe_uncached(server_id, data)
    # Serve the last known snapshot before touching the server lock: a
    # tools/call may hold that lock for up to 150 s, and an observation must
    # never queue behind it. The short TTL preserves prompt visibility of
    # state changes.
    cached = server.observation_cache
    if cached is not None and time.monotonic() - server.observation_cache_at < _OBSERVATION_CACHE_TTL_S:
        return copy.deepcopy(cached)
    if not server.lock.acquire(timeout=_OBSERVATION_LOCK_TIMEOUT_S):
        return _stale_observation(server)
    try:
        # Another caller may have refreshed the snapshot while this one waited.
        cached = server.observation_cache
        if cached is not None and time.monotonic() - server.observation_cache_at < _OBSERVATION_CACHE_TTL_S:
            return copy.deepcopy(cached)
        result = _observe_uncached(server_id, data)
        server.observation_cache = copy.deepcopy(result)
        server.observation_cache_at = time.monotonic()
        return result
    finally:
        server.lock.release()


def _observe_uncached(server_id: str, data: dict[str, Any]) -> dict[str, Any]:
    try:
        source = DockerImageSource.model_validate(data["source"])
    except (KeyError, ValidationError) as exc:
        raise BrokerError("invalid observation source", 400) from exc
    try:
        image_reference(source)
    except ImageMissingError:
        return _observation("image-missing", "unknown")
    container = _inspect(server_id)
    if container is None:
        return _observation("container-missing", "unknown")
    host_config: object = container.get("HostConfig")
    raw_mounts: object = container.get("Mounts")
    network_mode: object = (
        cast(dict[str, object], host_config).get("NetworkMode")
        if isinstance(host_config, dict) else None
    )
    effective_mounts: list[dict[str, object]] = []
    if isinstance(raw_mounts, list):
        for raw_mount in cast(list[object], raw_mounts):
            if not isinstance(raw_mount, dict):
                continue
            mount = cast(dict[str, object], raw_mount)
            mount_type = mount.get("Type")
            destination = mount.get("Destination")
            if isinstance(mount_type, str) and isinstance(destination, str):
                effective_mounts.append({
                    "type": mount_type,
                    "destination": destination,
                    "readWrite": mount.get("RW") is True,
                })
    effective: dict[str, object] = {
        "network": network_mode if isinstance(network_mode, str) else "unknown",
        "mounts": effective_mounts,
    }
    state = container.get("State")
    running = isinstance(state, dict) and cast(dict[str, object], state).get("Running") is True
    if not running:
        return _observation("stopped", "disconnected", effective=effective)
    try:
        tools = _discover(server_id)
    except BrokerError:
        return _observation("running", "disconnected", effective=effective)
    return _observation("running", "connected", tools=tools, effective=effective)


class ManagedServer:
    def __init__(self, server_id: str, source: DockerImageSource, host: DockerHostConfig,
                 resource_limits: SpawnResources | None = None) -> None:
        self.server_id = server_id
        self.source = source
        self.host = host
        self.resource_limits = resource_limits
        self.active = True
        self.disabled: set[str] = set()
        self.tools: list[str] = []
        self.resources: list[str] = []
        self.resource_templates: list[str] = []
        self.prompts: list[str] = []
        self.resources_supported = False
        self.prompts_supported = False
        self.lock = threading.RLock()
        self.transport_uncertain = False
        self.observation_cache: dict[str, Any] | None = None
        self.observation_cache_at = 0.0


def _managed_server_from_state(server_id: str, state: object) -> ManagedServer:
    if not isinstance(state, dict):
        raise BrokerError("invalid managed state", 400)
    values = cast(dict[str, Any], state)
    if set(values) != {"source", "configuration", "active", "tools_disabled", "tools"}:
        raise BrokerError("invalid managed state", 400)
    try:
        source = DockerImageSource.model_validate(values["source"])
        host = DockerHostConfig.model_validate(values["configuration"])
        active = values["active"]
        disabled = values["tools_disabled"]
        tools = values["tools"]
        if (type(active) is not bool or not isinstance(disabled, list) or
            not all(isinstance(name, str) for name in cast(list[object], disabled)) or
            not isinstance(tools, list) or
            not all(isinstance(name, str) for name in cast(list[object], tools))):
            raise ValueError("invalid managed state")
        disabled_names = cast(list[str], disabled)
        tool_names = cast(list[str], tools)
        if not set(disabled_names).issubset(tool_names):
            raise ValueError("disabled tools must be discovered tools")
    except (KeyError, ValidationError, ValueError) as exc:
        raise BrokerError("invalid managed state", 400) from exc
    server = ManagedServer(server_id, source, host)
    server.active = active
    server.disabled = set(disabled_names)
    server.tools = tool_names
    return server


def action(op: str, server_id: str, data: dict[str, Any]) -> dict[str, Any]:
    if op not in ADMIN or not SERVER_ID.fullmatch(server_id):
        raise BrokerError("unsupported broker action", 400)
    if op == "status":
        if data:
            raise BrokerError("unsupported broker status fields", 400)
        with _LOCK:
            return {"registered": server_id in _STORE}
    ready()
    if op == "health":
        if data:
            raise BrokerError("unsupported broker health fields", 400)
        try:
            policy = load_acquisition_policy()
            acquisition_supported = bool(policy.allowed_repositories and policy.allowed_platforms)
        except AcquisitionPolicyError:
            acquisition_supported = False
        return {"ready": True, "minimumMountsSupported": True,
                "supportedNetworks": ["none", "bridge"], "appMountsSupported": True,
                "catalogAcquisitionSupported": acquisition_supported}
    if op == "observe":
        if set(data) != {"source"}:
            raise BrokerError("unsupported observation fields", 400)
        return _observe(server_id, data)
    if op == "acquire":
        if set(data) != {"reference", "platform"}:
            raise BrokerError("unsupported catalog acquisition fields", 400)
        return _acquire(data.get("reference"), data.get("platform"))
    fields = {"install": {"source", "configuration", "resources"}, "configure": {"configuration"},
              "update-image": {"source"}, "disable-tool": {"tool"}, "enable-tool": {"tool"},
              "reconcile": {"source", "configuration", "active", "tools_disabled"},
              "recover": {"source", "configuration", "active", "tools_disabled", "running"},
              "hydrate": {"source", "configuration", "active", "tools_disabled", "tools"},
              "exclude": {"expected_confirmation"}, "acquire": {"reference", "platform"}}
    if set(data) - fields.get(op, set()):
        raise BrokerError("unsupported broker action fields", 400)
    if op == "exclude" and data.get("expected_confirmation") != server_id:
        raise BrokerError("confirmation must equal server_id", 400)
    with _LOCK:
        server = _STORE.get(server_id)
        if op == "install":
            if server is not None or _inspect(server_id) is not None:
                raise BrokerError("server already installed")
            try:
                source = DockerImageSource.model_validate(data["source"])
                host = DockerHostConfig.model_validate(data["configuration"])
                raw_resources = data.get("resources")
                resource_limits = (
                    SpawnResources.model_validate(raw_resources)
                    if raw_resources is not None else None)
            except (KeyError, ValidationError) as exc:
                raise BrokerError("invalid image or configuration", 400) from exc
            server = ManagedServer(server_id, source, host, resource_limits)
            _STORE[server_id] = server
        elif op == "hydrate":
            hydrated = _managed_server_from_state(server_id, data)
            # The container's own host configuration records the policy it was
            # created under, so a rehydrated server keeps its resource bounds.
            hydrated.resource_limits = _container_limits(_inspect(server_id))
            if server is None:
                server = hydrated
                _STORE[server_id] = server
            return {"registered": True}
        elif op in {"reconcile", "recover"}:
            try:
                source = DockerImageSource.model_validate(data["source"])
                host = DockerHostConfig.model_validate(data["configuration"])
                active = data["active"]
                disabled = data["tools_disabled"]
                desired_running = data.get("running", active)
                if (type(active) is not bool or type(desired_running) is not bool or
                    not isinstance(disabled, list) or not all(isinstance(t, str) for t in cast(list[object], disabled))):
                    raise ValueError("invalid reconcile state")
            except (KeyError, ValidationError, ValueError) as exc:
                raise BrokerError("invalid reconcile state", 400) from exc
            if op == "recover":
                # A recovery removes the existing container. Refuse a
                # container this broker does not own before the in-memory
                # store is mutated, so a rejected recovery leaves no trace.
                _inspect(server_id)
            if server is None:
                server = ManagedServer(server_id, source, host)
                _STORE[server_id] = server
            else:
                server.source, server.host = source, host
            server.active, server.disabled = active, set(cast(list[str], disabled))
            if op == "recover":
                _remove(server_id)
                server.tools = []
                if server.active and desired_running:
                    _spawn(server)
                    server.tools = _discover(server_id)
                return {"running": _running(server_id), "tools": server.tools}
        elif server is None:
            if op == "exclude":
                if _inspect(server_id) is not None:
                    _remove(server_id)
                return {"running": False, "tools": []}
            raise BrokerError("unknown server_id", 404)
    assert server is not None
    with server.lock:
        # Any manager intent can change connectivity/configuration. Invalidate
        # before attempting it, including failed mutations and restarts.
        server.observation_cache = None
        server.observation_cache_at = 0.0
        if op in {"install", "reconcile"}:
            try:
                if server.active:
                    container = _inspect(server_id)
                    if container is None:
                        _spawn(server)
                    elif op == "reconcile" and not _running(server_id):
                        server.tools = []
                        _start_stopped(server, container)
                    if _running(server_id):
                        server.tools = _discover(server_id)
                return {"running": _running(server_id), "tools": server.tools}
            except Exception:
                if op == "install":
                    _remove(server_id)
                    with _LOCK:
                        _STORE.pop(server_id, None)
                raise
        if op == "configure":
            try:
                new_host = DockerHostConfig.model_validate(data["configuration"])
            except (KeyError, ValidationError) as exc:
                raise BrokerError("invalid configuration", 400) from exc
            old = server.host
            _remove(server_id)
            server.host = new_host
            try:
                if server.active:
                    _spawn(server)
                    server.tools = _discover(server_id)
            except Exception:
                _remove(server_id)
                server.host = old
                if server.active:
                    _spawn(server)
                    server.tools = _discover(server_id)
                raise
        elif op == "update-image":
            try:
                next_source = DockerImageSource.model_validate(data["source"])
            except (KeyError, ValidationError) as exc:
                raise BrokerError("invalid image", 400) from exc
            if next_source == server.source:
                raise BrokerError("image identity is unchanged", 409)
            image_reference(next_source)
            old = server.source
            _remove(server_id)
            server.source = next_source
            try:
                if server.active:
                    _spawn(server)
                    server.tools = _discover(server_id)
            except Exception:
                _remove(server_id)
                server.source = old
                if server.active:
                    _spawn(server)
                    server.tools = _discover(server_id)
                raise
            server.disabled.intersection_update(server.tools)
        elif op == "restart":
            if not server.active:
                raise BrokerError("server inactive")
            _remove(server_id)
            _spawn(server)
            server.transport_uncertain = False
            server.tools = _discover(server_id)
        elif op in {"disable-tool", "enable-tool"}:
            tool = data.get("tool")
            if not isinstance(tool, str) or tool not in server.tools:
                raise BrokerError("unknown raw tool name", 400)
            (server.disabled.add if op == "disable-tool" else server.disabled.discard)(tool)
        elif op == "deactivate":
            server.active = False
            _remove(server_id)
        elif op == "activate":
            server.active = True
            if _inspect(server_id) is None:
                _spawn(server)
            server.tools = _discover(server_id)
        elif op == "stop":
            if not server.host.persistent or not server.active:
                raise BrokerError("persistent active server required")
            if _running(server_id):
                docker("stop", _name(server_id))
        elif op == "start":
            if not server.host.persistent or not server.active:
                raise BrokerError("persistent active server required")
            if _inspect(server_id) is None:
                _spawn(server)
            elif not _running(server_id):
                docker("start", _name(server_id))
            server.tools = _discover(server_id)
        elif op == "exclude":
            container = _inspect(server_id)
            mounts: object = container.get("Mounts") if container else []
            volume_names = [str(cast(dict[str, object], item).get("Name"))
                            for item in cast(list[object], mounts) if isinstance(item, dict)
                            and cast(dict[str, object], item).get("Type") == "volume"] if isinstance(mounts, list) else []
            server.active = False
            _remove(server_id)
            with _LOCK:
                _STORE.pop(server_id, None)
            return {"running": False, "volume_names": volume_names}
        return {"running": _running(server_id), "tools": server.tools}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass  # Never log headers, tool arguments, env or paths.

    def send_json(self, code: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        session = getattr(self, "_mcp_session", None)
        if isinstance(session, str):
            self.send_header("Mcp-Session-Id", session)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # A disconnected client must not obscure owned transport cleanup.

    def do_DELETE(self) -> None:  # noqa: N802
        # The broker's per-request sessions have no persistent HTTP session to
        # delete. MCP explicitly permits 405 for unsupported session termination.
        self.send_json(405 if self.authorized() else 401, {"error": "session termination unavailable"})

    def authorized(self) -> bool:
        token_file = Path(os.environ["PERCIVAL_BROKER_TOKEN_FILE"])
        try:
            if token_file.stat().st_mode & 0o037:
                return False
            token = token_file.read_text(encoding="utf-8").strip()
        except OSError:
            return False
        return len(token) >= 32 and hmac.compare_digest(
            self.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()
        )

    def do_POST(self) -> None:  # noqa: N802
        if not self.authorized():
            self.send_json(401, {"error": "unauthorized"})
            return
        payload: dict[str, Any] = {}
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                raise BrokerError("invalid payload size", 400)
            body: object = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise BrokerError("payload must be an object", 400)
            payload = cast(dict[str, Any], body)
            if self.path.startswith("/v1/"):
                op = self.path.removeprefix("/v1/")
                server_id = payload.get("server_id")
                if not isinstance(server_id, str) or not SERVER_ID.fullmatch(server_id):
                    raise BrokerError("invalid server_id", 400)
                result = action(op, server_id, {k: v for k, v in payload.items() if k != "server_id"})
            elif self.path.startswith("/mcp/"):
                server_id = self.path.removeprefix("/mcp/")
                if not SERVER_ID.fullmatch(server_id):
                    raise BrokerError("server not found", 404)
                method = payload.get("method")
                if method not in MCP:
                    raise BrokerError("unsupported MCP method", 400)
                with _LOCK:
                    server = _STORE.get(server_id)
                if server is None:
                    raise BrokerError("server not found", 404)
                session = self.headers.get("Mcp-Session-Id", "")
                if not isinstance(getattr(self, "_mcp_session", None), str):
                    # The broker owns the session identity it hands to the
                    # client. A client that already has one sends it back on
                    # a new connection; otherwise the broker assigns one now
                    # and returns it on every response of this connection.
                    self._mcp_session = session or uuid.uuid4().hex
                session = self._mcp_session
                if method == "notifications/cancelled":
                    params = payload.get("params")
                    request_id: object = (cast(dict[str, object], params).get("requestId")
                                          if isinstance(params, dict) else None)
                    if type(request_id) not in (str, int):
                        raise BrokerError("invalid cancellation request ID", 400)
                    with _LOCK:
                        active = _REQUESTS.get((server_id, session, cast(str | int, request_id)))
                        if active is not None:
                            active.cancelled.set()
                    self.send_response(202)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if method == "notifications/initialized":
                    self.send_response(202)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                with _admit_mcp_request(server, payload, session):
                    if not server.active:
                        raise BrokerError("server unavailable")
                    if method == "tools/call":
                        params = payload.get("params")
                        name = cast(dict[str, object], params).get("name") if isinstance(params, dict) else None
                        if not isinstance(name, str) or name in server.disabled or name not in server.tools:
                            raise BrokerError("tool unavailable")
                    elif method == "resources/list" and not server.resources_supported:
                        raise BrokerError("resources unavailable")
                    elif method == "resources/templates/list" and not server.resources_supported:
                        raise BrokerError("resource templates unavailable")
                    elif method == "resources/read":
                        params = payload.get("params")
                        uri = cast(dict[str, object], params).get("uri") if isinstance(params, dict) else None
                        discovered = isinstance(uri, str) and (
                            uri in server.resources
                            or any(
                                _uri_matches_template(uri, template)
                                for template in server.resource_templates
                            )
                        )
                        if not server.resources_supported or not discovered:
                            raise BrokerError("resource unavailable")
                    elif method == "prompts/list" and not server.prompts_supported:
                        raise BrokerError("prompts unavailable")
                    elif method == "prompts/get":
                        params = payload.get("params")
                        name = cast(dict[str, object], params).get("name") if isinstance(params, dict) else None
                        if not server.prompts_supported or not isinstance(name, str) or name not in server.prompts:
                            raise BrokerError("prompt unavailable")
                    result = _exchange(server_id, payload)
                    if method == "tools/list" and isinstance(result.get("result"), dict):
                        listed = result["result"].get("tools", [])
                        result["result"]["tools"] = [t for t in listed if isinstance(t, dict) and cast(dict[str, object], t).get("name") not in server.disabled]
                    elif method == "resources/list" and isinstance(result.get("result"), dict):
                        listed = result["result"].get("resources", [])
                        result["result"]["resources"] = [
                            item for item in listed if isinstance(item, dict)
                            and cast(dict[str, object], item).get("uri") in server.resources
                        ]
                    elif method == "resources/templates/list" and isinstance(result.get("result"), dict):
                        listed = result["result"].get("resourceTemplates", [])
                        result["result"]["resourceTemplates"] = [
                            item for item in listed if isinstance(item, dict)
                            and cast(dict[str, object], item).get("uriTemplate")
                            in server.resource_templates
                        ]
                    elif method == "prompts/list" and isinstance(result.get("result"), dict):
                        listed = result["result"].get("prompts", [])
                        result["result"]["prompts"] = [
                            item for item in listed if isinstance(item, dict)
                            and cast(dict[str, object], item).get("name") in server.prompts
                        ]
            else:
                raise BrokerError("not found", 404)
            self.send_json(200, result)
        except (BrokerError, ValueError, TypeError, KeyError, OSError) as exc:
            error = exc if isinstance(exc, BrokerError) else BrokerError("invalid broker request", 400)
            if isinstance(exc, DuplicateRequestError):
                # A duplicate request is a JSON-RPC error, not a transport
                # failure. A 4xx here makes the MCP SDK mark the whole
                # server as failed, which is disproportionate for a retry of
                # a request that was never executed twice.
                self.send_json(200, {"jsonrpc": "2.0", "id": payload.get("id"), "error": {
                    "code": -32000, "message": "Request already in flight",
                }})
            elif isinstance(exc, BrokerError) and str(exc) == "MCP request cancelled":
                self.send_json(200, {"jsonrpc": "2.0", "id": payload.get("id"), "error": {
                    "code": 0, "message": "Request cancelled",
                }})
            else:
                self.send_json(error.status, {"error": str(error)})


class DrainingThreadingHTTPServer(http.server.ThreadingHTTPServer):
    """Stop accepting requests, then bound the wait for active handlers."""

    daemon_threads = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._drain_condition = threading.Condition()
        self._active_requests = 0

    def process_request(self, request: Any, client_address: Any) -> None:
        with self._drain_condition:
            self._active_requests += 1
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._finish_request()
            raise

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._finish_request()

    def _finish_request(self) -> None:
        with self._drain_condition:
            self._active_requests -= 1
            self._drain_condition.notify_all()

    def wait_for_drain(self, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        with self._drain_condition:
            while self._active_requests:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._drain_condition.wait(remaining)
            return True


SHUTDOWN_DRAIN_SECONDS = 25


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    if args.port < 1 or args.port > 65535:
        raise SystemExit("invalid broker port")
    if not Path(os.environ["PERCIVAL_BROKER_TOKEN_FILE"]).is_file():
        raise SystemExit("broker token unavailable")
    ready()
    service = DrainingThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("percival mcp broker ready", flush=True)
    stopping = threading.Event()

    def request_shutdown(_signum: int, _frame: Any) -> None:
        if stopping.is_set():
            return
        stopping.set()
        print(f"broker shutdown requested; draining for up to {SHUTDOWN_DRAIN_SECONDS}s", flush=True)
        # BaseServer.shutdown() must run on a thread other than serve_forever().
        threading.Thread(target=service.shutdown, name="broker-shutdown", daemon=True).start()

    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)
    try:
        service.serve_forever()
        drained = service.wait_for_drain(SHUTDOWN_DRAIN_SECONDS)
        print("broker requests drained" if drained else "broker drain deadline exceeded", flush=True)
    finally:
        service.server_close()
    if not drained:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
