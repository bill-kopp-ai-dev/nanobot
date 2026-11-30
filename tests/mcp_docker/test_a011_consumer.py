"""Percival consumes the A-011 fixture against a Docker double.

The IaC preflight remains the owner of the claim and writer-lock contract.
This test executes the fixture the IaC consumes and proves the three product
points: a second writer is refused, a second installation identity is refused,
and a refusal does not run the consumer command.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

CONSUMER = Path(__file__).parent / "fixtures" / "a011" / "consumer.py"
PREFLIGHT = (
    Path(__file__).resolve().parents[3] / "positronic-bean-IaC" / "scripts" / "preflight.py"
)


def _docker_double(path: Path) -> None:
    path.write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "state_path = Path(os.environ['FAKE_DOCKER_STATE'])\n"
        "state = json.loads(state_path.read_text()) if state_path.exists() else {'networks': {}}\n"
        "args = sys.argv[1:]\n"
        "def save():\n"
        "    state_path.write_text(json.dumps(state))\n"
        "if args[:2] == ['info', '--format'] and args[2] == '{{.ID}}':\n"
        "    print('daemon-fixture')\n"
        "    raise SystemExit(0)\n"
        "if args[:2] == ['network', 'inspect']:\n"
        "    labels = state['networks'].get(args[2])\n"
        "    if labels is None:\n"
        "        print('missing', file=sys.stderr)\n"
        "        raise SystemExit(1)\n"
        "    print(json.dumps(labels))\n"
        "    raise SystemExit(0)\n"
        "if args[:2] == ['network', 'create']:\n"
        "    labels = {}\n"
        "    name = args[-1]\n"
        "    tokens = args[2:-1]\n"
        "    index = 0\n"
        "    while index < len(tokens):\n"
        "        if tokens[index] == '--label':\n"
        "            key, value = tokens[index + 1].split('=', 1)\n"
        "            labels[key] = value\n"
        "            index += 2\n"
        "            continue\n"
        "        index += 1\n"
        "    if name in state['networks']:\n"
        "        print('exists', file=sys.stderr)\n"
        "        raise SystemExit(1)\n"
        "    state['networks'][name] = labels\n"
        "    save()\n"
        "    print(name)\n"
        "    raise SystemExit(0)\n"
        "if args[:2] == ['network', 'rm']:\n"
        "    state['networks'].pop(args[2], None)\n"
        "    save()\n"
        "    raise SystemExit(0)\n"
        "print('unexpected', args, file=sys.stderr)\n"
        "raise SystemExit(1)\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def _run(state: Path, docker: Path, installation_id: str, command: list[str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DOCKER_BIN"] = str(docker)
    env["FAKE_DOCKER_STATE"] = str(state)
    return subprocess.run(
        [sys.executable, str(CONSUMER), "--preflight-script", str(PREFLIGHT),
         "--installation-id", installation_id, "--", *command],
        env=env, capture_output=True, text=True, check=False,
    )


@pytest.fixture
def preflight() -> Path:
    if not PREFLIGHT.is_file():
        pytest.skip(f"IaC preflight is not beside this checkout: {PREFLIGHT}")
    return PREFLIGHT


def test_second_writer_second_identity_and_unchanged_state(tmp_path: Path, preflight: Path) -> None:
    del preflight
    docker = tmp_path / "docker"
    state = tmp_path / "state.json"
    marker = tmp_path / "mutated"
    _docker_double(docker)

    first = _run(state, docker, "percival-fixture", ["python", "-c", "print('ok')"])
    assert first.returncode == 0, first.stderr
    claimed = json.loads(state.read_text())

    rejected_identity = _run(
        state, docker, "other-installation", ["python", "-c", f"open({str(marker)!r}, 'w').write('x')"],
    )
    assert rejected_identity.returncode == 2
    assert "already claimed" in rejected_identity.stderr
    assert not marker.exists()
    assert json.loads(state.read_text()) == claimed

    hold = tmp_path / "hold"
    release = tmp_path / "release"
    hold_command = [
        sys.executable, "-c",
        "import sys, time; from pathlib import Path; "
        "Path(sys.argv[1]).write_text('held'); "
        "deadline = time.time() + 10\n"
        "while not Path(sys.argv[2]).exists() and time.time() < deadline:\n"
        "    time.sleep(0.05)\n",
        str(hold), str(release),
    ]
    env = os.environ.copy()
    env["DOCKER_BIN"] = str(docker)
    env["FAKE_DOCKER_STATE"] = str(state)
    held = subprocess.Popen(
        [sys.executable, str(CONSUMER), "--preflight-script", str(PREFLIGHT),
         "--installation-id", "percival-fixture", "--", *hold_command],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        deadline = time.monotonic() + 5
        while not hold.exists():
            assert held.poll() is None
            assert time.monotonic() < deadline
            time.sleep(0.05)
        during = json.loads(state.read_text())
        second = _run(
            state, docker, "percival-fixture",
            ["python", "-c", f"open({str(marker)!r}, 'w').write('writer')"],
        )
        assert second.returncode == 2
        assert "writer lock" in second.stderr
        assert not marker.exists()
        assert json.loads(state.read_text()) == during
    finally:
        release.write_text("go")
        held.wait(timeout=5)
