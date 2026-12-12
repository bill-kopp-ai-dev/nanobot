#!/usr/bin/env python3
"""Proof of the new gateway state bind over the release candidate.

Plan 10 (docs/plans/10-2026-12-11-percival-user-machine-install.md), Fase 1.

Plan 09 moved the instance state from /home/nanobot/.nanobot to
/home/nanobot/.percival and left the image validation pending in its gate.
This proof closes that part with the candidate the release will promote:

* the candidate bytes carry the new default: the product module resolves the
  instance state to /home/nanobot/.percival, the entrypoint uses
  $HOME/.percival, and the old container path is absent from the image;
* the running gateway resolves its own config to /home/nanobot/.percival, and
  the old path does not exist in the container;
* the container keeps exactly one mount, the state bind, with no Docker
  socket, and the state the gateway creates lands in that bind on the host
  side, with no legacy tree next to it.

The candidate comes from the preserved tar, the exact bytes the release scan
covered, and the recipe is the rehearsal copy of the Phase 2 installation
recipe, pinned by digest. Nothing here touches the operator HOME,
~/.percival, ~/.nanobot, the live Percival, the host Docker context or any
remote. The sub-rehearsal of the broker profile stays with the IaC Plan 04.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
STATE = "/home/nanobot/.percival"
LEGACY_STATE = "/home/nanobot/.nanobot"
STATE_UID = 1000

IMAGE_PROBE = """
import json
from pathlib import Path
from nanobot import product

entrypoint = Path("/usr/local/bin/entrypoint.sh").read_text()
module = Path(product.__file__).read_text()
print(json.dumps({
    "state_dir_name": product.STATE_DIR_NAME,
    "container_state_dir": product.CONTAINER_STATE_DIR,
    "image_account_home": product.IMAGE_ACCOUNT_HOME,
    "legacy_state_dir_exists": Path("/home/nanobot/.nanobot").exists(),
    "legacy_container_path_in_module": "/home/nanobot/.nanobot" in module,
    "entrypoint_uses_new_state": "$HOME/.percival" in entrypoint,
    "entrypoint_uses_legacy_state": "$HOME/.nanobot" in entrypoint,
}))
"""

RESOLUTION_PROBE = """
import json
from pathlib import Path
from nanobot import product
from nanobot.config.paths import get_config_path

print(json.dumps({
    "home": str(Path.home()),
    "config_path": str(get_config_path()),
    "state_dir": str(product.state_dir()),
    "container_state_dir": product.CONTAINER_STATE_DIR,
    "legacy_dir_exists": Path("/home/nanobot/.nanobot").exists(),
    "state_entries": sorted(p.name for p in Path(product.CONTAINER_STATE_DIR).iterdir()),
}))
"""


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


install = _load_module("percival_install_smoke", ROOT / "scripts" / "percival-install-smoke.py")


class BindProof(install.InstallRehearsal):
    """Proof of the new state bind over the digest-pinned candidate."""

    def __init__(self, args, scratch: Path):
        super().__init__(args, scratch)
        self.name = "percival-bind-" + uuid.uuid4().hex[:12]
        self.registry_name = self.name + "-registry"
        self.gateway = self.name + "-nanobot-gateway-1"
        self.image_probe = {}
        self.resolution = {}

    def image_default(self):
        """The candidate bytes must carry the new instance state, not the old one."""
        probe = json.loads(self.docker(
            "run", "--rm", "--network", "none", "--entrypoint", "python",
            self.args.gateway_image, "-c", IMAGE_PROBE).stdout)
        self.image_probe = probe
        assert probe["state_dir_name"] == ".percival", probe
        assert probe["container_state_dir"] == STATE, probe
        assert probe["image_account_home"] == "/home/nanobot", probe
        assert probe["legacy_state_dir_exists"] is False, probe
        assert probe["legacy_container_path_in_module"] is False, probe
        assert probe["entrypoint_uses_new_state"] is True, probe
        assert probe["entrypoint_uses_legacy_state"] is False, probe
        self.record("the candidate bytes resolve the instance state to " + STATE,
                    state_dir_name=probe["state_dir_name"],
                    container_state_dir=probe["container_state_dir"],
                    image_account_home=probe["image_account_home"])

    def resolved_state(self):
        """The running gateway must resolve its own config to the new path."""
        probe = json.loads(self.exec(self.gateway, RESOLUTION_PROBE).stdout)
        self.resolution = probe
        assert probe["home"] == "/home/nanobot", probe
        assert probe["state_dir"] == STATE, probe
        assert probe["config_path"] == STATE + "/config.json", probe
        assert probe["container_state_dir"] == STATE, probe
        assert probe["legacy_dir_exists"] is False, probe
        self.record("the running gateway resolves its config to " + STATE + "/config.json",
                    config_path=probe["config_path"],
                    state_entries=probe["state_entries"])

    def state_bind(self):
        """The state must live in the single bind, with no legacy tree beside it."""
        info = self.inspect(self.gateway)
        mounts = info["Mounts"]
        assert [m["Destination"] for m in mounts] == [STATE], mounts
        assert mounts[0]["Type"] == "bind", mounts
        assert not any("docker.sock" in m["Source"] for m in mounts), mounts
        state = self.scratch / "home" / ".percival"
        assert state.is_dir(), state
        assert mounts[0]["Source"].endswith("/home/.percival"), mounts
        runtime = state / "run" / "gateway.json"
        assert runtime.is_file(), runtime
        entries = sorted(p.name for p in state.iterdir())
        for expected in ("cron", "run", "sessions", "webui", "workspace"):
            assert expected in entries, entries
        assert not (self.scratch / "home" / ".nanobot").exists()
        self.record("the gateway state lands in the single bind and no legacy tree appears",
                    mount_source=mounts[0]["Source"],
                    mount_destination=mounts[0]["Destination"],
                    runtime_file=runtime.name,
                    state_entries=entries)

    def journey(self):
        self.contract()
        self.image_default()
        self.up()
        self.resolved_state()
        self.state_bind()
        self.graceful_stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway-image", required=True,
                        help="tag the candidate carries in the preserved tar")
    parser.add_argument("--artifact-tar", required=True,
                        help="preserved docker image save archive of the candidate")
    parser.add_argument("--artifact-sha256", required=True,
                        help="expected SHA-256 of the preserved archive")
    parser.add_argument("--source-sha", required=True,
                        help="full revision the candidate was built from")
    parser.add_argument("--registry-image", default=install.REGISTRY_IMAGE)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    args = parser.parse_args()
    if not args.scratch_parent.is_dir():
        parser.error("scratch parent must already exist")
    scratch = Path(tempfile.mkdtemp(prefix="bind-", dir=args.scratch_parent.resolve()))
    scratch.chmod(0o755)
    rehearsal = BindProof(args, scratch)
    completed = False
    try:
        rehearsal.start()
        rehearsal.journey()
        completed = True
    except BaseException:
        rehearsal.diagnostics()
        raise
    finally:
        evidence = scratch / "results.json"
        evidence.write_text(json.dumps({
            "completed": completed,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "images": rehearsal.ids,
            "registry": {"repository": install.REGISTRY_REPOSITORY,
                         "tag": install.REGISTRY_TAG,
                         "digest": rehearsal.registry_digest},
            "bind": {"container_state_dir": STATE,
                     "legacy_container_state_dir": LEGACY_STATE,
                     "image_probe": rehearsal.image_probe,
                     "resolution": rehearsal.resolution},
            "checks": rehearsal.results,
        }, indent=2) + "\n")
        rehearsal.cleanup()
        print(f"Evidence: {evidence}", flush=True)


if __name__ == "__main__":
    main()
