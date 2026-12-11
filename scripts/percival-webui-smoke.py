#!/usr/bin/env python3
"""WebUI activation rehearsal for the Percival candidate image.

Plan 10 (docs/plans/10-2026-12-11-percival-user-machine-install.md), Fase 1.

The rehearsal activates the installation Compose on the disposable Engine and
exercises the WebUI through the canonical host ports:

* the refusal when the canonical host ports are occupied is exercised against
  a disposable listener on the same ports: the operator removed the live
  instance on 2026-12-11 and it stays removed until the end of the plan;
* the removal step records that the live instance is gone, and ~/.percival
  and ~/.nanobot stay untouched either way;
* the disposable fixture publishes the Engine ports on the host loopback, so
  the WebUI is verified on 127.0.0.1:18790 and 127.0.0.1:8765 of the host;
* /auth/login, /webui/bootstrap and the authenticated WebSocket follow the
  pattern of tests/webui/test_gateway_webui_smoke.py;
* a disposable session is opened through the interface and re-read after a
  gateway restart, with a new login;
* a synthetic provider fixture answers the turn that needs a response;
* the served page and its assets are compared with the ones packaged in the
  image;
* the core readiness is recorded without any provider configuration.

The candidate comes from the preserved tar, not from a rebuild: the rehearsal
loads the exact bytes that the release scan covered. The Compose is the
rehearsal copy of the Phase 2 installation recipe, the one the installation
rehearsal already validated, with the Engine-internal publication bound to
every interface of the disposable Engine; the host loopback guarantee is
provided by the fixture, which is the boundary the distribution Compose
publishes on the host itself.

Nothing here touches the operator's real HOME, ~/.percival, ~/.nanobot, the
live Percival beyond the authorised removal, the host Docker context or any
remote.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from urllib.parse import quote

try:
    import httpx
    import websockets
except ModuleNotFoundError as error:  # pragma: no cover - rehearsal environment
    raise SystemExit(
        "the WebUI rehearsal needs httpx and websockets: run it with the "
        "rehearsal interpreter, for example .worktrees/venv-main/bin/python"
    ) from error

ROOT = Path(__file__).resolve().parents[1]
STATE = "/home/nanobot/.percival"
STATE_UID = 1000
STATE_GID = 1000
GATEWAY_PORT = 18790
WEBUI_PORT = 8765
HOST_GATEWAY_PORT = GATEWAY_PORT
HOST_WEBUI_PORT = WEBUI_PORT
PROVIDER_PORT = 8080
PROVIDER_ALIAS = "provider"
ENGINE_VERSION = "27.5.1"
PROJECT = "percival-webui-smoke"
WEBUI_PASSWORD = "smoke-instance-aurora-7742"
PROVIDER_ANSWER = "synthetic-provider-answer"
DIST = "/app/nanobot/web/dist"
DURABLE_STATE = (
    "auth",
    "cache",
    "cli-apps",
    "config.json",
    "config-backups",
    "cron",
    "history",
    "mcp-docker",
    "media",
    "sessions",
    "webui",
)


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


i2 = _load_module("percival_i2_runtime_smoke", ROOT / "scripts" / "percival-i2-runtime-smoke.py")
install = _load_module("percival_install_smoke", ROOT / "scripts" / "percival-install-smoke.py")
run = i2.run
install_compose = install.install_compose


def _manifest_strings(payload: object) -> list[str]:
    """Collect every string of a manifest, recursively."""
    found: list[str] = []
    if isinstance(payload, str):
        found.append(payload)
    elif isinstance(payload, dict):
        for value in payload.values():
            found.extend(_manifest_strings(value))
    elif isinstance(payload, list):
        for value in payload:
            found.extend(_manifest_strings(value))
    return found


class PortHolder:
    """A disposable listener that owns the canonical host ports.

    The live Percival instance was removed by the operator decision of
    2026-12-11 and stays removed until the end of the plan, so the refusal
    path of the activation is exercised against a throwaway listener that
    this rehearsal owns and releases.
    """

    def __init__(self, ports: tuple[int, ...]) -> None:
        self.ports = ports
        self._sockets: list[socket.socket] = []
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def start(self) -> None:
        for port in self.ports:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", port))
            sock.listen(16)
            sock.settimeout(0.2)
            self._sockets.append(sock)
        self._thread = threading.Thread(target=self._serve, name="port-holder", daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while not self._stop.is_set():
            for sock in self._sockets:
                try:
                    connection, _ = sock.accept()
                except TimeoutError:
                    continue
                except OSError:
                    return
                connection.close()

    def owns(self, port: int) -> bool:
        """Report whether the listener still answers on the port."""
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=5):
                return True
        except OSError:
            return False

    def stop(self) -> None:
        self._stop.set()
        for sock in self._sockets:
            sock.close()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self._sockets.clear()


class WebUiRehearsal:
    """Phase 1 WebUI rehearsal on the disposable Engine."""

    def __init__(self, args: argparse.Namespace, scratch: Path) -> None:
        self.args = args
        self.scratch = scratch
        self.results: list[dict[str, object]] = []
        self.ids: dict[str, str] = {}
        self.operator_home = Path(args.operator_home).resolve()
        self.home = Path(args.rehearsal_home).resolve()
        self.fixture_name = args.fixture_name
        self.socket = self.home / ".engine" / "docker.sock"
        self.state_dir = self.home / ".percival"
        self.compose_file = self.home / "rehearsal" / "compose.yml"
        self.gateway = f"{PROJECT}-nanobot-gateway-1"
        self.provider = f"{PROJECT}-provider"
        self.client_id = "webui-rehearsal"
        self.chat_id = ""
        self.live_containers: list[dict[str, object]] = []
        self.removal: dict[str, object] = {}
        self.client = httpx.Client(trust_env=False, timeout=20.0)

    # -- plumbing ----------------------------------------------------------

    def record(self, name: str, **details: object) -> None:
        self.results.append({"check": name, "status": "passed", **details})
        print(f"PASS: {name}", flush=True)

    def outer_env(self) -> dict[str, str]:
        env = dict(os.environ)
        env.pop("DOCKER_HOST", None)
        env.pop("DOCKER_CONTEXT", None)
        return env

    def inner_env(self) -> dict[str, str]:
        env = self.outer_env()
        env["DOCKER_HOST"] = f"unix://{self.socket}"
        env["HOME"] = str(self.home)
        return env

    def outer_docker(self, *args: str, **kwargs: object) -> subprocess.CompletedProcess:
        return run(["docker", *args], env=self.outer_env(), **kwargs)

    def docker(self, *args: str, **kwargs: object) -> subprocess.CompletedProcess:
        return run(["docker", *args], env=self.inner_env(), **kwargs)

    def compose(self, *args: str, **kwargs: object) -> subprocess.CompletedProcess:
        return run(
            ["docker", "compose", "-p", PROJECT, "-f", str(self.compose_file), *args],
            env=self.inner_env(),
            **kwargs,
        )

    def host_listeners(self) -> dict[int, list[str]]:
        listeners: dict[int, list[str]] = {}
        for line in run(["ss", "-H", "-ltn"]).stdout.splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            address, _, port = parts[3].rpartition(":")
            try:
                listeners.setdefault(int(port), []).append(address)
            except ValueError:
                continue
        return listeners

    def published_ports(self) -> list[tuple[str, int, int]]:
        """Parse the fixture publication into (host address, host port, Engine port)."""
        parsed: list[tuple[str, int, int]] = []
        for spec in self.args.publish:
            host, _, container = spec.rpartition(":")
            address, _, port = host.rpartition(":")
            parsed.append((address, int(port), int(container)))
        return parsed

    def state_snapshot(self) -> dict[str, tuple[int, int]]:
        snapshot: dict[str, tuple[int, int]] = {}
        for root in (self.operator_home / ".percival", self.operator_home / ".nanobot"):
            if not root.is_dir():
                continue
            for path in sorted(root.rglob("*")):
                try:
                    stat = path.stat()
                except OSError:
                    continue
                snapshot[f"{root.name}/{path.relative_to(root)}"] = (stat.st_size, stat.st_mtime_ns)
        return snapshot

    @staticmethod
    def _is_durable(key: str) -> bool:
        name = key.split("/", 1)[1]
        return any(name == entry or name.startswith(entry + "/") for entry in DURABLE_STATE)

    def state_diff(self, before: dict[str, tuple[int, int]],
                   after: dict[str, tuple[int, int]]) -> dict[str, list[str]]:
        missing = sorted(key for key in before if key not in after)
        added = sorted(key for key in after if key not in before)
        changed = sorted(key for key in before if key in after and before[key] != after[key])
        return {"missing": missing, "added": added, "changed": changed}

    # -- guards ------------------------------------------------------------

    def guard_paths(self) -> None:
        """Refuse a rehearsal HOME that could reach the operator's own state."""
        assert self.home != self.operator_home, self.home
        for protected in (self.operator_home / ".percival", self.operator_home / ".nanobot"):
            assert protected != self.home, protected
            assert protected not in self.home.parents, protected
        assert self.home.is_dir(), self.home
        self.record("HOME de ensaio fora do HOME real e do estado vivo do Percival",
                    rehearsal_home=str(self.home), operator_home=str(self.operator_home))

    def guard_rehearsal_environment(self) -> None:
        """Confer HOME, DOCKER_HOST and the Engine before the first write."""
        assert os.environ["HOME"] == str(self.home), os.environ.get("HOME")
        assert os.environ["DOCKER_HOST"] == f"unix://{self.socket}", os.environ.get("DOCKER_HOST")
        version = self.docker("version", "--format", "{{.Server.Version}}").stdout.strip()
        assert version == ENGINE_VERSION, version
        assert (self.home / ".percival-disposable-home").is_file(), self.home
        self.record("ambiente descartável ativo antes da primeira escrita",
                    home=str(self.home), docker_host=os.environ["DOCKER_HOST"], engine=version)

    # -- the live instance --------------------------------------------------

    def inventory_live_instance(self) -> None:
        compose_ids = self.outer_docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=nanobot").stdout.split()
        managed_ids = self.outer_docker(
            "ps", "-aq", "--filter", "label=io.positronic.managed=mcp").stdout.split()
        containers: list[dict[str, object]] = []
        for container_id in compose_ids + managed_ids:
            info = json.loads(self.outer_docker("inspect", container_id).stdout)[0]
            containers.append({
                "name": info["Name"].lstrip("/"),
                "image": info["Config"]["Image"],
                "id": info["Id"][:19],
                "status": info["State"]["Status"],
                "compose_project": (info["Config"]["Labels"] or {}).get("com.docker.compose.project"),
                "managed": (info["Config"]["Labels"] or {}).get("io.positronic.managed"),
            })
        self.live_containers = containers
        self.record("instância viva inventariada antes da remoção autorizada",
                    containers=containers)

    def port_refusal(self) -> None:
        """The activation refuses while the canonical host ports are occupied.

        The live instance was removed by the operator decision of 2026-12-11
        and stays removed until the end of the plan, so the ports are held by
        a disposable listener this rehearsal owns and releases. The refusal is
        observed on the same activation path the rehearsal uses afterwards.
        """
        holder = PortHolder((GATEWAY_PORT, WEBUI_PORT))
        holder.start()
        try:
            listeners = self.host_listeners()
            for port in (GATEWAY_PORT, WEBUI_PORT):
                assert port in listeners, listeners
                assert all(address.startswith("127.") for address in listeners[port]), listeners[port]
            before = self.state_snapshot()
            result = self.fixture_up()
            assert result.returncode != 0, result.stdout
            combined = (result.stdout + result.stderr).lower()
            assert "port is already allocated" in combined or "address already in use" in combined, combined[-1500:]
            leftovers = self.outer_docker(
                "ps", "-aq", "--filter", f"name={self.fixture_name}").stdout.split()
            deadline = time.monotonic() + 30
            while leftovers and time.monotonic() < deadline:
                # The daemon removes the container it could not start on its own.
                time.sleep(1)
                leftovers = self.outer_docker(
                    "ps", "-aq", "--filter", f"name={self.fixture_name}").stdout.split()
            if leftovers:
                self.fixture_down()
                leftovers = self.outer_docker(
                    "ps", "-aq", "--filter", f"name={self.fixture_name}").stdout.split()
            assert not leftovers, leftovers
            for port in (GATEWAY_PORT, WEBUI_PORT):
                assert holder.owns(port), port
            after = self.state_snapshot()
            diff = self.state_diff(before, after)
            lost_durable = [key for key in diff["missing"] if self._is_durable(key)]
            assert not lost_durable, lost_durable
            self.record("a ativação recusa as portas canônicas ocupadas, sem mutar o estado do operador",
                        refusal=[line for line in combined.splitlines() if "port" in line][:2],
                        holder_ports=[GATEWAY_PORT, WEBUI_PORT],
                        durable_entries_lost=lost_durable,
                        state_entries=len(after))
        finally:
            holder.stop()

    def _live_container_ids(self) -> list[str]:
        """List the containers of the live instance on the host daemon."""
        ids = self.outer_docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=nanobot").stdout.split()
        ids += self.outer_docker(
            "ps", "-aq", "--filter", "label=io.positronic.managed=mcp").stdout.split()
        return ids

    def remove_live_instance(self) -> None:
        """Remove the live instance, as authorised, preserving its state.

        The operator removed the live instance on 2026-12-11 and it stays
        removed until the end of the plan. When the inventory is empty the
        step records the skip instead of reporting a removal that did not
        happen.
        """
        if not self._live_container_ids():
            assert (self.operator_home / ".percival").is_dir()
            assert (self.operator_home / ".nanobot").is_dir()
            self.removal = {
                "skipped": True,
                "reason": "the operator removed the live instance on 2026-12-11",
                "removed": [],
            }
            self.record("remoção da instância viva não se aplica: o operador já a removeu em 11/12",
                        removed=[], durable_entries_lost=[],
                        state_entries=len(self.state_snapshot()))
            return
        before = self.state_snapshot()
        stopped: list[dict[str, object]] = []
        for name in ("nanobot-percival-mcp-broker-1", "nanobot-nanobot-gateway-1"):
            result = self.outer_docker("stop", "--time", "60", name, ok=False)
            stopped.append({"name": name, "returncode": result.returncode})
        removed: list[str] = []
        for label in ("label=com.docker.compose.project=nanobot", "label=io.positronic.managed=mcp"):
            ids = self.outer_docker("ps", "-aq", "--filter", label).stdout.split()
            if not ids:
                continue
            names = []
            for container_id in ids:
                info = json.loads(self.outer_docker("inspect", container_id).stdout)[0]
                names.append(info["Name"].lstrip("/"))
            self.outer_docker("rm", "-f", *ids, ok=False)
            removed.extend(names)
        remaining = self.outer_docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=nanobot").stdout.split()
        remaining += self.outer_docker(
            "ps", "-aq", "--filter", "label=io.positronic.managed=mcp").stdout.split()
        assert not remaining, remaining
        after = self.state_snapshot()
        diff = self.state_diff(before, after)
        lost_durable = [key for key in diff["missing"] if self._is_durable(key)]
        assert not lost_durable, lost_durable
        assert (self.operator_home / ".percival").is_dir()
        assert (self.operator_home / ".nanobot").is_dir()
        self.removal = {
            "stopped": stopped,
            "removed": removed,
            "state_diff": diff,
            "durable_entries_lost": lost_durable,
        }
        self.record("remoção autorizada da instância viva, com o estado em ~/.percival e ~/.nanobot preservado",
                    stopped=stopped, removed=removed,
                    durable_entries_lost=lost_durable, state_entries=len(after))

    # -- the disposable environment -----------------------------------------

    def fixture_up(self) -> subprocess.CompletedProcess:
        command = [str(ROOT / "scripts" / "percival-disposable-env.sh"), "up",
                   "--home", str(self.home), "--name", self.fixture_name]
        for spec in self.args.publish:
            command += ["--publish", spec]
        return subprocess.run(command, capture_output=True, text=True,
                              env=self.outer_env(), timeout=300)

    def start_fixture(self) -> None:
        result = self.fixture_up()
        assert result.returncode == 0, result.stdout + result.stderr
        exports: dict[str, str] = {}
        for line in result.stdout.splitlines():
            if line.startswith("export "):
                key, _, value = line[len("export "):].partition("=")
                exports[key] = value.strip().strip("'\"")
        assert "HOME" in exports and "DOCKER_HOST" in exports, result.stdout
        self.home = Path(exports["HOME"]).resolve()
        self.socket = Path(exports["DOCKER_HOST"].removeprefix("unix://"))
        self.state_dir = self.home / ".percival"
        self.compose_file = self.home / "rehearsal" / "compose.yml"
        os.environ["HOME"] = str(self.home)
        os.environ["DOCKER_HOST"] = f"unix://{self.socket}"
        self.guard_rehearsal_environment()
        listeners = self.host_listeners()
        published = self.published_ports()
        assert sorted(engine for _, _, engine in published) == sorted([GATEWAY_PORT, WEBUI_PORT]), published
        for address, port, _ in published:
            assert address == "127.0.0.1", published
            assert port in listeners, listeners
            assert listeners[port] == ["127.0.0.1"], listeners[port]
        self.record("fixture descartável publicado no loopback do host",
                    fixture=self.fixture_name, publication=self.args.publish,
                    listeners={str(port): listeners[port] for _, port, _ in published})

    def fixture_down(self) -> None:
        subprocess.run(
            [str(ROOT / "scripts" / "percival-disposable-env.sh"), "down",
             "--name", self.fixture_name],
            capture_output=True, text=True, env=self.outer_env(), timeout=180,
        )

    # -- the candidate and the installation recipe --------------------------

    def load_candidate(self) -> None:
        archive = Path(self.args.artifact_tar).resolve()
        assert archive.is_file(), archive
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        assert digest == self.args.artifact_sha256, digest
        self.docker("load", "-i", str(archive), timeout=900)
        info = json.loads(self.docker("image", "inspect", self.args.gateway_image).stdout)[0]
        assert info["Os"] == "linux" and info["Architecture"] == "amd64", info
        labels = info["Config"]["Labels"]
        assert labels["org.opencontainers.image.version"] == self.args.image_version, labels
        assert labels["org.opencontainers.image.revision"] == self.args.source_sha, labels
        self.ids[self.args.gateway_image] = info["Id"]
        self.record("candidata preservada carregada no Engine descartável",
                    artifact=archive.name, sha256=digest, image_id=info["Id"])

    def write_compose(self) -> None:
        self.compose_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir.chmod(0o700)
        text = install_compose(self.args.gateway_image, str(self.state_dir), engine_bind="0.0.0.0")
        self.compose_file.write_text(text, encoding="utf-8")
        self.record("Compose de instalação de ensaio renderizado a partir do gerador do produto",
                    compose=str(self.compose_file), state_source=str(self.state_dir))

    def compose_contract(self) -> None:
        self.compose("--profile", "cli", "config", "--quiet")
        config = json.loads(self.compose("--profile", "cli", "config", "--format", "json").stdout)
        (self.scratch / "compose.rendered.json").write_text(json.dumps(config, indent=2))
        gateway = config["services"]["nanobot-gateway"]
        cli = config["services"]["nanobot-cli"]
        for service, name in ((gateway, "gateway"), (cli, "cli")):
            assert "build" not in service, name
            assert service["platform"] == "linux/amd64", name
            assert service["image"] == self.args.gateway_image, name
            assert service["user"] == f"{STATE_UID}:{STATE_GID}", name
            assert service["init"] is True, name
            assert service["read_only"] is True, name
            binds = [v for v in service["volumes"] if v["target"] == STATE]
            assert len(binds) == 1, (name, service["volumes"])
            assert binds[0]["type"] == "bind", binds[0]
            assert binds[0]["source"] == str(self.state_dir), binds[0]
            assert not any("docker.sock" in v["source"] for v in service["volumes"]), name
        ports = {str(p["published"]): p for p in gateway["ports"]}
        assert set(ports) == {str(GATEWAY_PORT), str(WEBUI_PORT)}, ports
        for published, port in ports.items():
            assert port["host_ip"] == "0.0.0.0", (published, port)
        assert int(gateway["mem_limit"]) == 2048 * 1024 * 1024, gateway.get("mem_limit")
        assert int(gateway["memswap_limit"]) == 2560 * 1024 * 1024, gateway.get("memswap_limit")
        assert gateway["stop_grace_period"] in ("1m0s", "60s"), gateway.get("stop_grace_period")
        assert gateway["environment"]["PERCIVAL_DOCKER_GATEWAY_HOST"] == "0.0.0.0"
        assert cli["profiles"] == ["cli"], cli.get("profiles")
        assert not cli.get("ports"), cli.get("ports")
        assert not cli.get("healthcheck"), cli.get("healthcheck")
        assert not cli.get("restart"), cli.get("restart")
        source = self.compose_file.read_text(encoding="utf-8")
        assert source.count("create_host_path: false") == 2, source
        self.record("contrato do Compose conferido antes da ativação",
                    ports={key: value["host_ip"] for key, value in ports.items()},
                    state_source=str(self.state_dir), user=f"{STATE_UID}:{STATE_GID}")

    def set_access_password(self) -> None:
        # The rehearsal state is disposable and owned by this run: a verifier
        # left by an earlier rehearsal is replaced, never carried over.
        verifier = self.state_dir / "auth" / "verifier.json"
        if verifier.is_file():
            verifier.unlink()
        code = (
            "from pathlib import Path\n"
            "from nanobot.access.credential import AccessCredential\n"
            f"AccessCredential(Path('{STATE}')).set_password('{WEBUI_PASSWORD}')\n"
        )
        self.docker("run", "--rm", "--user", f"{STATE_UID}:{STATE_GID}",
                    "--volume", f"{self.state_dir}:{STATE}",
                    "--entrypoint", "python", self.args.gateway_image, "-c", code, timeout=300)
        assert verifier.is_file(), verifier
        self.record("verificador de acesso gravado no estado descartável pelo código da imagem",
                    path="auth/verifier.json", mode=oct(verifier.stat().st_mode & 0o777))

    def write_config(self, *, with_provider: bool) -> None:
        config: dict[str, object] = {
            "agents": {
                "defaults": {
                    "workspace": f"{STATE}/workspace",
                    "maxToolIterations": 1,
                    "dream": {"enabled": False},
                },
            },
            "channels": {
                "websocket": {"enabled": True, "host": "127.0.0.1", "port": WEBUI_PORT},
            },
            "gateway": {"host": "127.0.0.1", "port": GATEWAY_PORT, "heartbeat": {"enabled": False}},
        }
        if with_provider:
            defaults = config["agents"]["defaults"]  # type: ignore[index]
            assert isinstance(defaults, dict)
            defaults["provider"] = "custom"
            defaults["model"] = "custom/smoke-model"
            config["providers"] = {
                "custom": {
                    "apiKey": "smoke-fixture-key",
                    "apiBase": f"http://{PROVIDER_ALIAS}:{PROVIDER_PORT}/v1",
                },
            }
        path = self.state_dir / "config.json"
        path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        self.record("configuração de ensaio gravada no estado descartável",
                    provider=bool(with_provider), path="config.json")

    # -- activation and health ------------------------------------------------

    def activate(self) -> None:
        self.compose("up", "-d", "--no-build", "nanobot-gateway")
        self.wait_health()

    def wait_health(self, timeout: float = 180.0) -> dict:
        deadline = time.monotonic() + timeout
        payload: dict = {}
        last = ""
        while time.monotonic() < deadline:
            try:
                response = self.client.get(f"http://127.0.0.1:{HOST_GATEWAY_PORT}/health")
                last = response.text
                if response.status_code == 200:
                    payload = response.json()
                    return payload
            except httpx.HTTPError as error:
                last = str(error)
            time.sleep(1)
        raise AssertionError(f"the gateway did not become healthy on the host: {last}")

    def core_ready_without_provider(self) -> None:
        payload = self.wait_health()
        assert payload["ready"] is True, payload
        assert payload["status"] == "ok", payload
        assert payload["websocket"] == "running", payload
        page = self.client.get(f"http://127.0.0.1:{HOST_WEBUI_PORT}/",
                               headers={"Accept-Encoding": "identity"})
        assert page.status_code == 200, page.status_code
        cookie = self.login()
        bootstrap = self.bootstrap(cookie)
        self.bootstrap_payload = bootstrap
        self.record("core pronto e WebUI servida sem qualquer configuração de provedor",
                    health=payload, page_bytes=len(page.content),
                    model_name=bootstrap["model_name"])

    # -- the WebUI session -----------------------------------------------------

    def login(self) -> str:
        response = self.client.post(
            f"http://127.0.0.1:{HOST_WEBUI_PORT}/auth/login",
            json={"password": WEBUI_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 200, (response.status_code, response.text)
        cookie_header = response.headers.get("Set-Cookie", "")
        for raw in cookie_header.split(","):
            if raw.strip().startswith("percival_session="):
                return raw.split(";", 1)[0].split("=", 1)[1].strip()
        raise AssertionError(f"login did not return a session cookie: {cookie_header!r}")

    def bootstrap(self, cookie: str) -> dict:
        response = self.client.get(
            f"http://127.0.0.1:{HOST_WEBUI_PORT}/webui/bootstrap",
            headers={"Cookie": f"percival_session={cookie}"},
        )
        assert response.status_code == 200, (response.status_code, response.text)
        payload = response.json()
        for key in ("token", "api_token", "ws_url", "model_name", "terminal"):
            assert key in payload, sorted(payload)
        return payload

    async def _recv_until(self, ws: object, event: str, timeout: float = 90.0) -> dict:
        deadline = time.monotonic() + timeout
        seen: list[dict[str, object]] = []
        while time.monotonic() < deadline:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=30)  # type: ignore[attr-defined]
            except asyncio.TimeoutError:
                break
            payload = json.loads(raw)
            seen.append({
                "event": payload.get("event"),
                "detail": payload.get("detail"),
                "reason": payload.get("reason"),
                "text": str(payload.get("text") or "")[:200],
            })
            if payload.get("event") == event:
                return payload
        raise AssertionError(f"websocket event {event!r} was not received; seen={seen}")

    async def _ws_script(self, token: str, steps: list[tuple[dict, list[str]]]) -> list[dict]:
        ws_url = str(self.bootstrap_payload["ws_url"])
        url = f"{ws_url}?token={quote(token, safe='')}&client_id={self.client_id}"
        collected: list[dict] = []
        async with websockets.connect(url, open_timeout=30) as ws:
            collected.append(await self._recv_until(ws, "ready"))
            for command, expected in steps:
                await ws.send(json.dumps(command))
                for event in expected:
                    payload = await self._recv_until(ws, event)
                    collected.append(payload)
                    if event == "attached" and payload.get("chat_id"):
                        self.chat_id = str(payload["chat_id"])
        return collected

    def ws_script(self, token: str, steps: list[tuple[dict, list[str]]]) -> list[dict]:
        return asyncio.run(self._ws_script(token, steps))

    async def _ws_turn(self, token: str, chat_id: str, content: str, turn_id: str) -> dict:
        """Run one turn and collect the answer the gateway streams back."""
        ws_url = str(self.bootstrap_payload["ws_url"])
        url = f"{ws_url}?token={quote(token, safe='')}&client_id={self.client_id}"
        deltas: list[str] = []
        events: list[str] = []
        async with websockets.connect(url, open_timeout=30) as ws:
            await self._recv_until(ws, "ready")
            await ws.send(json.dumps({"type": "attach", "chat_id": chat_id}))
            await self._recv_until(ws, "attached")
            await ws.send(json.dumps({
                "type": "message",
                "chat_id": chat_id,
                "content": content,
                "webui": True,
                "turn_id": turn_id,
            }))
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=30)  # type: ignore[attr-defined]
                except asyncio.TimeoutError:
                    break
                payload = json.loads(raw)
                name = str(payload.get("event"))
                events.append(name)
                if name == "delta":
                    deltas.append(str(payload.get("text") or ""))
                if name == "turn_end":
                    break
        return {"text": "".join(deltas), "events": events}

    def ws_turn(self, token: str, chat_id: str, content: str, turn_id: str) -> dict:
        return asyncio.run(self._ws_turn(token, chat_id, content, turn_id))

    def open_discardable_session(self) -> None:
        cookie = self.login()
        bootstrap = self.bootstrap(cookie)
        self.bootstrap_payload = bootstrap
        events = self.ws_script(bootstrap["token"], [
            ({"type": "new_chat"}, ["attached", "session_updated"]),
        ])
        assert self.chat_id, events
        ready = events[0]
        assert ready.get("client_id") == self.client_id, ready
        self.record("sessão descartável aberta pela interface WebUI",
                    chat_id=self.chat_id, client_id=ready.get("client_id"),
                    ws_url=bootstrap["ws_url"], events=[e.get("event") for e in events])

    def provider_fixture_up(self) -> None:
        source = ROOT / "scripts" / "percival-webui-provider-fixture.py"
        target = self.home / "rehearsal" / "provider-fixture.py"
        shutil.copyfile(source, target)
        network = f"{PROJECT}_default"
        self.docker("run", "-d", "--rm", "--name", self.provider, "--network", network,
                    "--network-alias", PROVIDER_ALIAS,
                    "--volume", f"{target}:/fixture/provider.py:ro",
                    "--entrypoint", "python", self.args.gateway_image,
                    "/fixture/provider.py", timeout=300)
        deadline = time.monotonic() + 60
        probe = self.docker("run", "--rm", "--network", network,
                            "--entrypoint", "python", self.args.gateway_image, "-c",
                            "import urllib.request; urllib.request.urlopen("
                            f"'http://{PROVIDER_ALIAS}:{PROVIDER_PORT}/v1/models', timeout=3)",
                            ok=False)
        while time.monotonic() < deadline:
            if probe.returncode == 0:
                break
            probe = self.docker("run", "--rm", "--network", network,
                                "--entrypoint", "python", self.args.gateway_image, "-c",
                                "import urllib.request; urllib.request.urlopen("
                                f"'http://{PROVIDER_ALIAS}:{PROVIDER_PORT}/v1/models', timeout=3)",
                                ok=False)
            time.sleep(1)
        assert probe.returncode == 0, probe.stderr[-1500:]
        self.record("fixture sintético de provedor no Engine descartável",
                    provider=PROVIDER_ALIAS, port=PROVIDER_PORT, network=network)

    def provider_backed_turn(self) -> None:
        cookie = self.login()
        bootstrap = self.bootstrap(cookie)
        self.bootstrap_payload = bootstrap
        assert bootstrap["model_name"] == "custom/smoke-model", bootstrap["model_name"]
        turn = self.ws_turn(bootstrap["token"], self.chat_id,
                             "responda com o fixture sintético", "webui-rehearsal-turn")
        assert "turn_end" in turn["events"], turn
        assert PROVIDER_ANSWER in turn["text"], turn
        self.record("turn respondido pelo fixture sintético de provedor na sessão da interface",
                    answer=turn["text"], events=turn["events"])

    def reread_after_restart(self) -> None:
        self.compose("restart", "--timeout", "60", "nanobot-gateway")
        payload = self.wait_health()
        assert payload["ready"] is True, payload
        cookie = self.login()
        bootstrap = self.bootstrap(cookie)
        self.bootstrap_payload = bootstrap
        events = self.ws_script(bootstrap["token"], [
            ({"type": "attach", "chat_id": self.chat_id}, ["attached"]),
        ])
        attached = next(e for e in events if e.get("event") == "attached")
        assert attached.get("chat_id") == self.chat_id, attached
        api_token = str(bootstrap["api_token"])
        key = f"websocket:{self.chat_id}"
        response = self.client.get(f"http://127.0.0.1:{HOST_WEBUI_PORT}/api/sessions",
                                   headers={"Authorization": f"Bearer {api_token}"})
        assert response.status_code == 200, response.status_code
        sessions = response.json()["sessions"]
        assert key in {row["key"] for row in sessions}, [row["key"] for row in sessions]
        encoded = quote(key, safe="")
        thread = self.client.get(
            f"http://127.0.0.1:{HOST_WEBUI_PORT}/api/sessions/{encoded}/webui-thread",
            headers={"Authorization": f"Bearer {api_token}"})
        assert thread.status_code == 200, thread.status_code
        contents = [
            str(event.get("text") or "")
            for event in thread.json()["events"]
        ]
        assert any("responda com o fixture sintético" in text for text in contents), contents
        assert any(PROVIDER_ANSWER in text for text in contents), contents
        self.record("sessão relida após o restart, com novo login",
                    chat_id=self.chat_id, session_key=key,
                    recovery_state=attached.get("recovery_state"),
                    thread_events=len(contents),
                    answer_present=any(PROVIDER_ANSWER in text for text in contents))

    # -- the packaged assets ---------------------------------------------------

    def packaged_assets(self) -> None:
        page = self.client.get(f"http://127.0.0.1:{HOST_WEBUI_PORT}/",
                               headers={"Accept-Encoding": "identity"})
        assert page.status_code == 200, page.status_code
        served_index = hashlib.sha256(page.content).hexdigest()
        manifest_response = self.client.get(
            f"http://127.0.0.1:{HOST_WEBUI_PORT}/asset-manifest.json",
            headers={"Accept-Encoding": "identity"})
        assert manifest_response.status_code == 200, manifest_response.status_code
        served_manifest = hashlib.sha256(manifest_response.content).hexdigest()
        manifest = manifest_response.json()
        entry_key = next((key for key, value in manifest.items()
                          if isinstance(value, dict) and value.get("src") == "index.html"), None)
        assert entry_key, sorted(manifest)[:5]
        entry = manifest[entry_key]
        files = [str(entry["file"])]
        for imported in entry.get("imports") or []:
            meta = manifest.get(imported)
            if isinstance(meta, dict) and meta.get("file"):
                files.append(str(meta["file"]))
        paths = ([f"{DIST}/index.html", f"{DIST}/asset-manifest.json"]
                 + [f"{DIST}/{name}" for name in files])
        packaged = self.docker("exec", self.gateway, "sha256sum", *paths).stdout
        digests: dict[str, str] = {}
        for line in packaged.splitlines():
            digest, _, packaged_path = line.partition("  ")
            digests[packaged_path.strip()] = digest
        assert served_index == digests[f"{DIST}/index.html"], (served_index, digests)
        assert served_manifest == digests[f"{DIST}/asset-manifest.json"], (served_manifest, digests)
        compared: list[str] = []
        for name in files:
            response = self.client.get(f"http://127.0.0.1:{HOST_WEBUI_PORT}/{name}",
                                       headers={"Accept-Encoding": "identity"})
            assert response.status_code == 200, (name, response.status_code)
            served = hashlib.sha256(response.content).hexdigest()
            assert served == digests[f"{DIST}/{name}"], (name, served, digests[f"{DIST}/{name}"])
            compared.append(name)
        self.record("página e assets servidos são os empacotados na imagem",
                    index_sha256=served_index, manifest_sha256=served_manifest,
                    assets=compared, asset_count=len(compared))

    # -- journey ---------------------------------------------------------------

    def journey(self) -> None:
        self.guard_paths()
        self.inventory_live_instance()
        self.port_refusal()
        self.remove_live_instance()
        self.start_fixture()
        self.load_candidate()
        self.write_compose()
        self.compose_contract()
        self.set_access_password()
        self.write_config(with_provider=False)
        self.activate()
        self.core_ready_without_provider()
        self.open_discardable_session()
        self.provider_fixture_up()
        self.write_config(with_provider=True)
        self.compose("restart", "--timeout", "60", "nanobot-gateway")
        self.wait_health()
        self.provider_backed_turn()
        self.reread_after_restart()
        self.packaged_assets()

    def teardown(self) -> None:
        self.compose("down", "--timeout", "60", ok=False)
        self.fixture_down()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway-image", required=True,
                        help="tag the candidate carries in the preserved tar")
    parser.add_argument("--artifact-tar", required=True,
                        help="preserved docker image save archive of the candidate")
    parser.add_argument("--artifact-sha256", required=True,
                        help="expected SHA-256 of the preserved archive")
    parser.add_argument("--source-sha", required=True,
                        help="full revision the candidate was built from")
    parser.add_argument("--image-version", default="0.2.1")
    parser.add_argument("--rehearsal-home", required=True,
                        help="disposable HOME the fixture owns")
    parser.add_argument("--fixture-name", default="percival-webui-fixture")
    parser.add_argument("--operator-home", default=os.environ.get("HOME", "/"),
                        help="the operator HOME that must stay untouched")
    parser.add_argument("--publish", action="append",
                        default=["127.0.0.1:18790:18790", "127.0.0.1:8765:8765"],
                        help="host publication of the Engine ports")
    parser.add_argument("--scratch-parent", type=Path, required=True)
    args = parser.parse_args()
    if not args.scratch_parent.is_dir():
        parser.error("scratch parent must already exist")
    scratch = Path(tempfile.mkdtemp(prefix="webui-", dir=args.scratch_parent.resolve()))
    scratch.chmod(0o755)
    rehearsal = WebUiRehearsal(args, scratch)
    completed = False
    try:
        rehearsal.journey()
        completed = True
    except BaseException:
        try:
            rehearsal.compose("logs", "--tail", "120", rehearsal.gateway, ok=False)
            logs = rehearsal.docker("logs", "--tail", "120", rehearsal.gateway, ok=False)
            (scratch / "gateway.log").write_text(logs.stdout + logs.stderr)
        except Exception:  # pragma: no cover - diagnostics only
            pass
        raise
    finally:
        evidence = scratch / "results.json"
        evidence.write_text(json.dumps({
            "completed": completed,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "images": rehearsal.ids,
            "live_instance": rehearsal.live_containers,
            "removal": rehearsal.removal,
            "checks": rehearsal.results,
        }, indent=2) + "\n")
        rehearsal.teardown()
        print(f"Evidence: {evidence}", flush=True)


if __name__ == "__main__":
    main()
