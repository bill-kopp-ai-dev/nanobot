import os
from pathlib import Path

from nanobot.config.loader import get_config_path, load_config
from nanobot.config.paths import (
    get_cli_history_path,
    get_cron_dir,
    get_data_dir,
    get_legacy_sessions_dir,
    get_logs_dir,
    get_media_dir,
    get_runtime_subdir,
    get_workspace_path,
    is_default_workspace,
)
from nanobot.product import STATE_DIR_NAME


def test_runtime_dirs_follow_config_path(monkeypatch, tmp_path: Path) -> None:
    config_file = tmp_path / "instance-a" / "config.json"
    monkeypatch.setattr("nanobot.config.paths.get_config_path", lambda: config_file)

    assert get_data_dir() == config_file.parent
    assert get_runtime_subdir("cron") == config_file.parent / "cron"
    assert get_cron_dir() == config_file.parent / "cron"
    assert get_logs_dir() == config_file.parent / "logs"


def test_media_dir_supports_channel_namespace(monkeypatch, tmp_path: Path) -> None:
    config_file = tmp_path / "instance-b" / "config.json"
    monkeypatch.setattr("nanobot.config.paths.get_config_path", lambda: config_file)

    assert get_media_dir() == config_file.parent / "media"
    assert get_media_dir("telegram") == config_file.parent / "media" / "telegram"


def test_instance_state_directory_is_percival() -> None:
    assert STATE_DIR_NAME == ".percival"


def test_shared_and_legacy_paths_remain_global() -> None:
    assert get_cli_history_path() == Path.home() / STATE_DIR_NAME / "history" / "cli_history"
    assert get_legacy_sessions_dir() == Path.home() / STATE_DIR_NAME / "sessions"


def test_workspace_path_is_explicitly_resolved(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    assert get_workspace_path() == tmp_path / STATE_DIR_NAME / "workspace"
    assert get_workspace_path("~/custom-workspace") == tmp_path / "custom-workspace"


def test_is_default_workspace_distinguishes_default_and_custom_paths() -> None:
    assert is_default_workspace(None) is True
    assert is_default_workspace(Path.home() / STATE_DIR_NAME / "workspace") is True
    assert is_default_workspace("~/custom-workspace") is False


def test_lone_nanobot_tree_is_not_read_or_moved(monkeypatch, tmp_path: Path) -> None:
    """A start does not open, copy, rename, or delete an unmigrated tree."""
    home = tmp_path / "home"
    legacy = home / ".nanobot"
    legacy.mkdir(parents=True)
    payload = b'{"agents":{"defaults":{"botName":"legacy-only"}}}\n'
    config = legacy / "config.json"
    session = legacy / "sessions" / "keep.jsonl"
    session.parent.mkdir()
    config.write_bytes(payload)
    session.write_bytes(b"legacy-session\n")
    before = {
        path.relative_to(home).as_posix(): path.read_bytes()
        for path in legacy.rglob("*")
        if path.is_file()
    }
    monkeypatch.setenv("HOME", str(home))
    for key in list(os.environ):
        if key.startswith("NANOBOT_"):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr("nanobot.config.loader._current_config_path", None)
    opened: list[str] = []
    real_open = Path.open

    def tracking_open(self: Path, *args: object, **kwargs: object):
        opened.append(os.fspath(self))
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", tracking_open)
    resolved = get_config_path()
    loaded = load_config()
    during = list(opened)
    monkeypatch.setattr(Path, "open", real_open)

    assert resolved == home / STATE_DIR_NAME / "config.json"
    assert loaded.agents.defaults.bot_name == "nanobot"
    assert not (home / STATE_DIR_NAME).exists()
    assert legacy.is_dir()
    after = {
        path.relative_to(home).as_posix(): path.read_bytes()
        for path in legacy.rglob("*")
        if path.is_file()
    }
    assert after == before
    legacy_files = {os.fspath(config), os.fspath(session)}
    assert not any(path in legacy_files for path in during)
    assert is_default_workspace(home / ".nanobot" / "workspace") is False
    assert is_default_workspace("~/.nanobot/workspace") is False
