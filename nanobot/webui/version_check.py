"""Version check for this checkout.

Percival has no published release, so ``check_for_update`` does not announce
one. The constants below name the HKUDS ``nanobot-ai`` project. They are not
fetched, and they are not retargeted at ``percival-ai``: that name is
unpublished, and another project's response is not an update for this checkout.
"""

from __future__ import annotations

from typing import Any

HKUDS_PYPI_JSON_URL = "https://pypi.org/pypi/nanobot-ai/json"
HKUDS_PYPI_PROJECT_URL = "https://pypi.org/project/nanobot-ai/"

__all__ = [
    "HKUDS_PYPI_JSON_URL",
    "HKUDS_PYPI_PROJECT_URL",
    "check_for_update",
]


def check_for_update() -> dict[str, Any] | None:
    """Return no update until a Percival release is published."""
    return None
