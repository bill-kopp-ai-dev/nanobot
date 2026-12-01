"""Opt-in SQLite import keeps the JSONL sources and can resume."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest

from nanobot.session.manager import SessionManager
from nanobot.session.sqlite_store import (
    SqliteHistoryError,
    SqliteSessionStore,
    candidate_is_active,
    import_history,
)
from tests.session.comparison_baseline import LONG_KEY, build_comparison_tree


def _hashes(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and "candidate" not in path.parts:
            found[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def test_sqlite_import_is_repeatable_and_inactive_until_complete(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    build_comparison_tree(root)
    sessions = next(
        path for path in (root / "data" / "sessions").iterdir() if any(path.glob("*.jsonl"))
    )
    webui = root / "data" / "webui"
    destination = root / "candidate" / "history.sqlite"
    before = _hashes(root)

    partial = import_history(
        sessions_dir=sessions,
        webui_dir=webui,
        destination=destination,
        suspend_after=1,
    )
    assert partial.status == "partial"
    assert candidate_is_active(destination) is False
    with pytest.raises(SqliteHistoryError, match="incomplete"):
        SqliteSessionStore(destination)

    report = import_history(sessions_dir=sessions, webui_dir=webui, destination=destination)
    assert report.status == "complete"
    assert _hashes(root) == before
    store = SqliteSessionStore(destination)
    try:
        keys = sorted(row["key"] for row in store.list_sessions())
        assert LONG_KEY in keys
        assert "websocket:private-kind" in keys
        assert len(store.load(LONG_KEY).messages) == 400
        malformed = store.load("websocket:malformed")
        assert malformed is not None and len(malformed.messages) == 1
        interrupted = store.load("websocket:interrupted")
        assert interrupted is not None
        assert interrupted.metadata["runtime_checkpoint"]["phase"] == "awaiting_tools"
        assert interrupted.provider_state is not None
        assert "runtime_checkpoint" not in store.read_metadata("websocket:interrupted")["metadata"]
        events = store.display_events(LONG_KEY)
        assert len(events) > 20
        assert events[-1]["text"] == "older-row"
        manager = SessionManager(root / "workspace-moved", store=store)
        resumed = manager.get_or_create("websocket:interrupted")
        resumed.metadata["runtime_checkpoint"] = {"phase": "final_response"}
        manager.save_runtime_checkpoint(resumed)
        assert store.load("websocket:interrupted").metadata["runtime_checkpoint"]["phase"] == (
            "final_response"
        )
    finally:
        store.close()

    repeated = import_history(sessions_dir=sessions, webui_dir=webui, destination=destination)
    assert repeated.details.get("repeat") == "unchanged"
    reopened = SqliteSessionStore(destination)
    try:
        assert len(reopened.load(LONG_KEY).messages) == 400
    finally:
        reopened.close()
    assert _hashes(root) == before


def test_sqlite_import_refuses_a_foreign_schema_and_a_changed_source(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    build_comparison_tree(root)
    sessions = next(
        path for path in (root / "data" / "sessions").iterdir() if any(path.glob("*.jsonl"))
    )
    webui = root / "data" / "webui"
    foreign = tmp_path / "foreign.sqlite"
    connection = sqlite3.connect(foreign)
    connection.execute("PRAGMA user_version = 99")
    connection.commit()
    connection.close()
    before = _hashes(root)
    with pytest.raises(SqliteHistoryError, match="unsupported schema version 99"):
        import_history(sessions_dir=sessions, webui_dir=webui, destination=foreign)
    assert _hashes(root) == before

    destination = tmp_path / "history.sqlite"
    import_history(sessions_dir=sessions, webui_dir=webui, destination=destination)
    target = next(sessions.glob("*.jsonl"))
    target.write_bytes(target.read_bytes() + b"\n")
    with pytest.raises(SqliteHistoryError, match="source changed after import"):
        import_history(sessions_dir=sessions, webui_dir=webui, destination=destination)
    store = SqliteSessionStore(destination)
    try:
        assert len(store.load(LONG_KEY).messages) == 400
    finally:
        store.close()
