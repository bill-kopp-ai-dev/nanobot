#!/usr/bin/env python3
"""A-012 shutdown rehearsal on a disposable Engine 27.5.1 daemon.

The outer daemon only starts one uniquely named privileged DinD container.
Gateway, broker, the slow MCP fixture, sockets and state stay inside it.
The script does not use live Percival state, credentials, ports or containers.

It needs prebuilt gateway and broker images. It does not pull or publish them.
Evidence is written only under the scratch directory given by --scratch-parent.
"""

from __future__ import annotations

import argparse
import json
import os
import select
import subprocess
import tempfile
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

DIND = "docker:27.5.1-dind@sha256:aa3df78ecf320f5fafdce71c659f1629e96e9de0968305fe1de670e0ca9176ce"
ROOT = Path(__file__).resolve().parents[1]
STATE = "/home/nanobot/.percival"
PASSWORD = "A012-fixture-2026!"
SERVER_ID = "a012fixture"


def run(args, *, env=None, input=None, ok=True, timeout=180):
    result = subprocess.run(
        args, env=env, input=input, text=True, capture_output=True, timeout=timeout,
    )
    if ok and result.returncode:
        raise RuntimeError(
            f"command failed ({result.returncode}): {args[:6]}\n"
            f"{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    return result


class Rehearsal:
    def __init__(self, args, scratch: Path):
        self.args = args
        self.scratch = scratch
        self.name = "percival-a012-" + uuid.uuid4().hex[:12]
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("PERCIVAL_", "NANOBOT_", "COMPOSE_", "DOCKER_"))
        }
        self.results: list[dict] = []
        self.ids: dict[str, str] = {}
        self.created = False

    def record(self, name: str, **details) -> None:
        self.results.append({"check": name, "status": "passed", **details})
        print(f"PASS: {name}", flush=True)

    def docker(self, *args, **kwargs):
        command = ["docker", "exec"]
        if kwargs.get("input") is not None:
            command.append("-i")
        return run([*command, self.name, "docker", *args], env=self.env, **kwargs)

    def compose(self, *args, **kwargs):
        compose_env = {
            key: value for key, value in self.env.items()
            if key.startswith(("PERCIVAL_", "NANOBOT_"))
        }
        (self.scratch / "compose.env").write_text(
            "".join(f"{key}={value}\n" for key, value in sorted(compose_env.items()))
        )
        return self.docker(
            "compose", "-p", self.name, "--env-file", "/fixture/compose.env",
            "-f", "/fixture/docker-compose.yml",
            "-f", "/fixture/docker-compose.mcp-broker.yml",
            "-f", "/fixture/compose.yaml", *args, **kwargs,
        )

    def cli(self, *args, **kwargs):
        return self.compose("run", "--rm", "--no-deps", "-T", "nanobot-cli", *args, **kwargs)

    def load(self, image: str) -> None:
        archive = self.scratch.parent / f"{self.name}-image.tar"
        run(["docker", "save", "-o", str(archive), image], timeout=300)
        with archive.open("rb") as payload:
            load = subprocess.run(
                ["docker", "exec", "-i", self.name, "docker", "load"],
                stdin=payload, capture_output=True, timeout=300,
            )
        archive.unlink(missing_ok=True)
        if load.returncode:
            raise RuntimeError(f"docker load failed for {image}: {load.stderr.decode()[-2000:]}")
        info = json.loads(self.docker("image", "inspect", image).stdout)[0]
        if info["Os"] != "linux" or info["Architecture"] != "amd64":
            raise RuntimeError(f"{image} is {info['Os']}/{info['Architecture']}")
        self.ids[image] = info["Id"]

    def start(self) -> None:
        run([
            "docker", "run", "-d", "--name", self.name, "--privileged",
            "-e", "DOCKER_TLS_CERTDIR=",
            "--mount", f"type=bind,src={self.scratch},dst=/fixture", DIND,
            "dockerd", "--host=unix:///var/run/docker.sock",
            "--host=tcp://127.0.0.1:2375",
        ])
        self.created = True
        deadline = time.monotonic() + 60
        while self.docker("info", ok=False).returncode:
            if time.monotonic() >= deadline:
                raise RuntimeError("disposable daemon did not start")
            time.sleep(1)
        version = self.docker("version", "--format", "{{.Server.Version}}").stdout.strip()
        if version != "27.5.1":
            raise RuntimeError(f"inner engine is {version}")
        self.record("disposable Engine 27.5.1", server=version)
        self.load(self.args.gateway_image)
        self.load(self.args.broker_image)
        socket_gid = run(
            ["docker", "exec", self.name, "stat", "-c", "%g", "/var/run/docker.sock"]
        ).stdout.strip()
        self.env.update({
            "PERCIVAL_STATE_HOST_PATH": "/fixture/state",
            "PERCIVAL_BROKER_TOKEN_HOST_PATH": "/fixture/state/mcp-docker/broker-token",
            "PERCIVAL_BROKER_TOKEN_GID": "65532",
            "PERCIVAL_DOCKER_SOCKET_GID": socket_gid,
            "PERCIVAL_GATEWAY_CONTAINER_NAME": self.name + "-nanobot-gateway-1",
            "PERCIVAL_MCP_BROKER_IMAGE": self.args.broker_image,
        })
        (self.scratch / "compose.yaml").write_text(
            "services:\n"
            "  nanobot-gateway:\n"
            f"    image: {self.args.gateway_image}\n"
            "    build: !reset null\n"
            "    restart: \"no\"\n"
            "    ports: !reset []\n"
            "  nanobot-cli:\n"
            f"    image: {self.args.gateway_image}\n"
            "    build: !reset null\n"
            "  percival-mcp-broker:\n"
            f"    image: {self.args.broker_image}\n"
            "    build: !reset null\n"
            "    restart: \"no\"\n"
        )
        for filename in ("docker-compose.yml", "docker-compose.mcp-broker.yml"):
            run(["docker", "cp", str(ROOT / filename), f"{self.name}:/fixture/{filename}"])
        (self.scratch / "state").mkdir()
        self.record("images loaded into the disposable daemon", images=self.ids)

    def prepare(self) -> None:
        self.cli("onboard", "--refresh")
        config_path = self.scratch / "state/config.json"
        config = json.loads(config_path.read_text())
        config["agents"]["defaults"].update({
            "model": "openai/gpt-4o-mini", "provider": "openai", "dream": {"enabled": False},
        })
        config["providers"]["openai"].update({
            "apiKey": "fixture-provider-unused", "apiBase": "http://127.0.0.1:9/v1",
        })
        config["gateway"]["heartbeat"]["enabled"] = False
        config_path.write_text(json.dumps(config))
        self.cli("onboard", "--refresh")
        self.cli("auth", "init", input=PASSWORD + "\n" + PASSWORD + "\n")
        token = self.scratch / "state/mcp-docker/broker-token"
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text(uuid.uuid4().hex + uuid.uuid4().hex)
        self.docker(
            "run", "--rm", "--user", "0:0", "--entrypoint", "sh",
            "--mount", "type=bind,src=/fixture/state,dst=/state",
            self.args.gateway_image, "-c",
            "chown 1000:65532 /state/mcp-docker/broker-token; chmod 640 /state/mcp-docker/broker-token",
        )
        self.compose("up", "-d", "--no-build", "--no-deps", "nanobot-gateway")
        self.compose("up", "-d", "--no-build", "percival-mcp-broker")
        gateway = self.env["PERCIVAL_GATEWAY_CONTAINER_NAME"]
        deadline = time.monotonic() + 90
        ready = False
        while time.monotonic() < deadline:
            probe = self.docker(
                "exec", gateway, "python", "-c",
                "from pathlib import Path; from nanobot.mcp_docker.client import BrokerClient; "
                f"assert BrokerClient(Path('{STATE}/mcp-docker/broker-token')).action('health','broker',{{}})['ready']",
                ok=False,
            )
            if probe.returncode == 0:
                ready = True
                break
            time.sleep(1)
        if not ready:
            gateway_logs = self.docker("logs", gateway, ok=False)
            broker_logs = self.docker("logs", self.name + "-percival-mcp-broker-1", ok=False)
            ps = self.docker("ps", "-a", ok=False)
            raise RuntimeError(
                "broker did not become ready\n"
                f"probe stdout: {probe.stdout[-1500:]}\nprobe stderr: {probe.stderr[-1500:]}\n"
                f"ps:\n{ps.stdout}\n{ps.stderr}\n"
                f"gateway logs:\n{gateway_logs.stdout[-2000:]}\n{gateway_logs.stderr[-2000:]}\n"
                f"broker logs:\n{broker_logs.stdout[-2000:]}\n{broker_logs.stderr[-2000:]}"
            )
        self.record("synthetic gateway and broker ready")

    def _driver(self, gateway: str, image_id: str, command: str):
        result = subprocess.run(
            [
                "docker", "exec", "-i", self.name, "docker", "exec", "-i",
                "-e", f"A012_FIXTURE_IMAGE_ID={image_id}",
                "-e", "A012_HOST_MARKER_DIR=/fixture/marker",
                gateway, "python", "-", command,
            ],
            input=(ROOT / "tests/mcp_docker/a012_driver.py").read_text(encoding="utf-8"),
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode:
            raise RuntimeError(f"driver {command} failed\n{result.stdout}\n{result.stderr}")
        return result

    def scenario(self) -> None:
        context = ROOT / "tests/mcp_docker/fixtures/a012"
        run(["docker", "cp", str(context), f"{self.name}:/fixture/a012"])
        image = self.name + "-a012:fixture"
        self.docker("build", "-t", image, "/fixture/a012")
        image_id = json.loads(self.docker("image", "inspect", image).stdout)[0]["Id"]
        run(["docker", "exec", self.name, "mkdir", "-p", "-m", "1777", "/fixture/marker"])
        gateway = self.env["PERCIVAL_GATEWAY_CONTAINER_NAME"]
        broker = self.name + "-percival-mcp-broker-1"
        driver = ROOT / "tests/mcp_docker/a012_driver.py"
        before = json.loads(self.docker("inspect", broker).stdout)[0]
        call = subprocess.Popen(
            [
                "docker", "exec", "-i", self.name, "docker", "exec", "-i",
                "-e", f"A012_FIXTURE_IMAGE_ID={image_id}",
                "-e", "A012_HOST_MARKER_DIR=/fixture/marker",
                "-e", "A012_CALL_SECONDS=12",
                gateway, "python", "-", "install",
            ],
            stdin=subprocess.PIPE, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        assert call.stdin is not None
        call.stdin.write(driver.read_text(encoding="utf-8"))
        call.stdin.close()
        assert call.stdout is not None
        started = time.monotonic()
        output = ""
        while "A012_CALL_STARTED" not in output:
            if time.monotonic() - started > 90:
                error = call.stderr.read() if call.stderr else ""
                raise RuntimeError(f"in-flight call did not start\n{output}\n{error}")
            ready, _, _ = select.select([call.stdout], [], [], 0.2)
            if ready:
                output += call.stdout.read(4096)
            if call.poll() is not None and "A012_CALL_STARTED" not in output:
                error = call.stderr.read() if call.stderr else ""
                raise RuntimeError(f"in-flight call exited early\n{output}\n{error}")
        # A012_CALL_STARTED is printed before execute(). The fixture writes
        # the marker only after tools/call is inside the container, on the
        # scratch bind. Stop the broker only while that sleep is still open.
        marker = self.scratch / "marker" / "call-started"
        marker_deadline = time.monotonic() + 25
        while not marker.is_file():
            if call.poll() is not None:
                error = call.stderr.read() if call.stderr else ""
                raise RuntimeError(f"call ended before the fixture marker\n{output}\n{error}")
            if time.monotonic() >= marker_deadline:
                error = call.stderr.read() if call.stderr else ""
                raise RuntimeError(f"fixture marker did not appear\n{output}\n{error}")
            time.sleep(0.05)
        self.record("tools/call in flight")
        self.docker("stop", "--time", "30", broker)
        stdout, stderr = call.communicate(timeout=40)
        output += stdout
        if call.returncode != 0 or "A012_CALL_COMPLETED" not in output:
            state = self.docker("inspect", "--format", "{{.State.ExitCode}} {{.State.Status}}", broker, ok=False)
            logs = self.docker("logs", broker, ok=False)
            raise RuntimeError(
                f"call did not finish during drain\n{output}\n{stderr}\n"
                f"broker state: {state.stdout} {state.stderr}\n"
                f"broker logs:\n{logs.stdout[-2500:]}\n{logs.stderr[-2500:]}"
            )
        after = json.loads(self.docker("inspect", broker).stdout)[0]
        logs = self.docker("logs", broker).stdout + self.docker("logs", broker).stderr
        if after["State"]["ExitCode"] != 0:
            raise RuntimeError(f"broker exit {after['State']['ExitCode']}")
        if "broker requests drained" not in logs:
            raise RuntimeError("drain message missing from broker logs")
        self.record(
            "SIGTERM drained the in-flight call",
            exit_code=after["State"]["ExitCode"],
            started_at=before["State"]["StartedAt"],
        )
        self.docker("start", broker)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            probe = self.docker(
                "exec", gateway, "python", "-c",
                "from pathlib import Path; from nanobot.mcp_docker.client import BrokerClient; "
                f"assert BrokerClient(Path('{STATE}/mcp-docker/broker-token')).action('health','broker',{{}})['ready']",
                ok=False,
            )
            if probe.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("broker did not recover")
        recovered = self._driver(gateway, image_id, "recover")
        if "A012_CALL_COMPLETED" not in recovered.stdout:
            raise RuntimeError(recovered.stdout + recovered.stderr)
        listed = self.docker(
            "ps", "-aq", "--filter", f"name=percival-mcp-{SERVER_ID}",
        ).stdout.split()
        if len(listed) != 1:
            raise RuntimeError(f"expected one fixture container, saw {listed}")
        fixture = json.loads(self.docker("inspect", listed[0]).stdout)[0]
        if fixture["RestartCount"] != 0:
            raise RuntimeError(f"RestartCount {fixture['RestartCount']}")
        self.record(
            "restart reconciled the same fixture instance",
            container_id=fixture["Id"],
            restart_count=fixture["RestartCount"],
        )
        cleaned = self._driver(gateway, image_id, "cleanup")
        if "A012_FIXTURE_CLEANED" not in cleaned.stdout:
            raise RuntimeError(cleaned.stdout + cleaned.stderr)
        self.record("fixture removed through the manager")

    def cleanup(self) -> None:
        if self.created:
            run(["docker", "rm", "-f", self.name], ok=False, timeout=60)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway-image", required=True)
    parser.add_argument("--broker-image", required=True)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get("PERCIVAL_DISPOSABLE_ENGINE29"):
        parser.error("refusing rehearsal: PERCIVAL_DISPOSABLE_ENGINE29 is set")
    if not args.scratch_parent.is_dir():
        parser.error("scratch parent must already exist")
    scratch = Path(tempfile.mkdtemp(prefix="a012-", dir=args.scratch_parent.resolve()))
    scratch.chmod(0o755)
    rehearsal = Rehearsal(args, scratch)
    completed = False
    try:
        rehearsal.start()
        rehearsal.prepare()
        rehearsal.scenario()
        completed = True
    except Exception:
        traceback.print_exc()
    finally:
        report = {
            "completed": completed,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "images": rehearsal.ids,
            "checks": rehearsal.results,
        }
        (scratch / "results.json").write_text(json.dumps(report, indent=2) + "\n")
        rehearsal.cleanup()
        print(f"Evidence: {scratch / 'results.json'}", flush=True)
        if not completed:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
