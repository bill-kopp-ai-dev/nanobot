from types import SimpleNamespace

import pytest

from nanobot.cli.webui_support import (
    _prepare_webui_bundle_for_gateway,
    _tcp_endpoint_reachable,
    _webui_endpoint_reachable,
)
from nanobot.config.schema import Config


@pytest.mark.parametrize(
    "mode",
    [
        pytest.param("warn", id="source_checkout_preserves_warn_only_gateway_startup"),
        pytest.param("skip", id="skip_mode_does_not_build_the_source_webui_bundle"),
    ],
)
def test_source_checkout_respects_webui_build_mode(monkeypatch, mode) -> None:
    modes: list[str] = []
    monkeypatch.setattr(
        "nanobot.cli.webui_support.inspect_webui_bundle",
        lambda: SimpleNamespace(source_available=True),
    )
    monkeypatch.setattr("nanobot.cli.webui_support._webui_channel_enabled", lambda _config: True)
    monkeypatch.setattr(
        "nanobot.cli.webui_support.ensure_webui_bundle",
        lambda **kwargs: modes.append(kwargs["mode"]),
    )

    _prepare_webui_bundle_for_gateway(Config(), mode=mode)

    assert modes == [mode]


def test_reachability_probes_treat_an_unusable_port_as_unreachable() -> None:
    """A port outside the valid range must not raise while probing.

    The startup probe parses the WebUI URL, and ``urlparse().port`` raises
    for a port above 65535. The probe has to answer "not reachable" so the
    gateway starts and reports the listener as unavailable.
    """
    assert _webui_endpoint_reachable("ws://127.0.0.1:70000/") is False
    assert _tcp_endpoint_reachable("127.0.0.1", 70000) is False
