"""Single sources for the distribution name and the instance state directory.

Shell, Compose, the image, and the WebUI form cannot import this module.
They repeat ``STATE_DIR_NAME`` and ``CONTAINER_STATE_DIR`` as literals.
The image account stays ``nanobot`` with home ``/home/nanobot``.
"""

from __future__ import annotations

import re
import tomllib
from functools import lru_cache
from pathlib import Path
from typing import cast

STATE_DIR_NAME = ".percival"
IMAGE_ACCOUNT_HOME = "/home/nanobot"
CONTAINER_STATE_DIR = f"{IMAGE_ACCOUNT_HOME}/{STATE_DIR_NAME}"

_PACKAGE_ROOT = Path(__file__).resolve().parent.parent


def state_dir(home: Path | None = None) -> Path:
    """Return the instance state directory for one home, or the current home."""
    return (Path.home() if home is None else home) / STATE_DIR_NAME


def default_config_path(home: Path | None = None) -> Path:
    """Return the default ``config.json`` under the instance state directory."""
    return state_dir(home) / "config.json"


def default_workspace_path(home: Path | None = None) -> Path:
    """Return the default workspace under the instance state directory."""
    return state_dir(home) / "workspace"


def default_config_display() -> str:
    """Return the default config path as shown in forms."""
    return f"~/{STATE_DIR_NAME}/config.json"


def default_workspace_display() -> str:
    """Return the default workspace path stored in config."""
    return f"~/{STATE_DIR_NAME}/workspace"


def wheel_file_stem(name: str) -> str:
    """Return the PEP 427 wheel filename stem for a distribution name."""
    return re.sub(r"[-_.]+", "_", name).lower()


def project_identity(root: Path | None = None) -> tuple[str, str]:
    """Read the checkout's ``[project]`` name and version."""
    pyproject = (root if root is not None else _PACKAGE_ROOT) / "pyproject.toml"
    project_raw = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project")
    if not isinstance(project_raw, dict):
        raise ValueError(f"project table is missing in {pyproject}")
    project = cast(dict[str, object], project_raw)
    name = project.get("name")
    version = project.get("version")
    if not isinstance(name, str) or not name or not isinstance(version, str) or not version:
        raise ValueError(f"project name and version are required in {pyproject}")
    return name, version


def project_version() -> str | None:
    """Return the checkout version, or None when pyproject cannot be read."""
    try:
        return project_identity()[1]
    except (OSError, ValueError, tomllib.TOMLDecodeError):
        return None


@lru_cache(maxsize=1)
def distribution_name() -> str:
    """Return the installed distribution name, or the checkout name.

    Callers use this instead of repeating a distribution string. An installed
    copy is authoritative because site-packages has no pyproject. A source
    import without metadata uses the checkout name.
    """
    installed = _installed_distribution_name()
    if installed is not None:
        return installed
    return project_identity()[0]


def _installed_distribution_name() -> str | None:
    try:
        from importlib.metadata import packages_distributions

        raw = packages_distributions().get("nanobot", [])
    except (ImportError, OSError, ValueError):
        return None
    names = [name for name in raw if name]
    if not names:
        return None
    if len(names) == 1:
        return names[0]
    try:
        wanted = project_identity()[0]
    except (OSError, ValueError, tomllib.TOMLDecodeError):
        return names[0]
    return wanted if wanted in names else names[0]
