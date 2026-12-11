import pytest

from nanobot.config.schema import ApiConfig, Config, GatewayConfig


def test_gateway_restart_mode_accepts_camel_alias():
    config = Config.model_validate({"gateway": {"restartMode": "exit"}})

    assert config.gateway.restart_mode == "exit"
    assert config.model_dump(by_alias=True)["gateway"]["restartMode"] == "exit"


def test_gateway_restart_mode_rejects_unknown_value():
    with pytest.raises(ValueError):
        GatewayConfig(restart_mode="service")


def test_listener_ports_outside_the_valid_range_are_refused():
    """A port above 65535 is a configuration error, refused at load.

    The value used to reach the runtime, where the port was used as-is and
    the gateway died with an unhandled error instead of naming the setting.
    """
    with pytest.raises(ValueError):
        GatewayConfig(port=70_000)

    with pytest.raises(ValueError):
        ApiConfig(port=70_000)
