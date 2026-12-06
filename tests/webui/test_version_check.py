from __future__ import annotations

from unittest.mock import MagicMock

import httpx
import pytest

import nanobot.webui.version_check as version_check


def test_unpublished_checkout_does_not_announce_an_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get = MagicMock(side_effect=AssertionError("PyPI must not be queried"))
    monkeypatch.setattr(httpx, "get", get)

    assert version_check.HKUDS_PYPI_JSON_URL == "https://pypi.org/pypi/nanobot-ai/json"
    assert version_check.HKUDS_PYPI_PROJECT_URL == "https://pypi.org/project/nanobot-ai/"
    assert version_check.check_for_update() is None
    assert version_check.check_for_update() is None
    get.assert_not_called()
