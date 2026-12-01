"""Imported history accepts a later turn and can return to JSONL."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

from nanobot.bus.queue import MessageBus
from nanobot.security.workspace_access import WORKSPACE_SCOPE_METADATA_KEY
from nanobot.session.manager import SessionManager
from nanobot.session.recovery import RECOVERY_METADATA_KEY, RecoveryCoordinator
from nanobot.session.sqlite_store import (
    SqliteHistoryError,
    SqliteSessionStore,
    backup_history,
    export_history,
    import_history,
)
from nanobot.session.types import SessionTypes
from nanobot.webui.transcript import build_webui_thread_response
from tests.session.comparison_baseline import (
    INTERRUPTED_KEY,
    LONG_KEY,
    MEDIA_REFERENCE,
    PAGE_LIMIT,
    PRIVATE_KIND_KEY,
    SCOPED_KEYS,
    build_comparison_tree,
)


def _hashes(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if {"candidate", "returned"} & set(path.parts):
            continue
        found[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def _namespace(root: Path) -> Path:
    return next(path for path in (root / "data" / "sessions").iterdir() if any(path.glob("*.jsonl")))


@pytest.mark.asyncio
async def test_later_writes_survive_backup_and_jsonl_return(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    build_comparison_tree(root)
    sessions = _namespace(root)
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
    report = import_history(sessions_dir=sessions, webui_dir=webui, destination=destination)
    assert report.status == "complete"

    restarted = SqliteSessionStore(destination)
    try:
        assert len(restarted.load(LONG_KEY).messages) == 400
        with pytest.raises(SqliteHistoryError, match="already active"):
            backup_history(destination, root / "candidate" / "while-open.sqlite")
    finally:
        restarted.close()

    early = backup_history(destination, root / "candidate" / "before-later.sqlite")
    assert early.integrity == "ok"
    assert early.mode == 0o600
    assert (early.uid, early.gid) == (os.getuid(), os.getgid())
    assert early.required_free_bytes <= shutil.disk_usage(destination.parent).free

    store = SqliteSessionStore(destination)
    try:
        listed = store.list_sessions()
        metadata = {
            row["key"]: store.read_metadata(row["key"])["metadata"] for row in listed
        }
        kinds = SessionTypes()
        visible = [key for key, item in metadata.items() if kinds.public_history(item)]
        assert PRIVATE_KIND_KEY not in visible
        assert LONG_KEY in visible
        assert metadata[SCOPED_KEYS[0]][WORKSPACE_SCOPE_METADATA_KEY]["project_path"] == "/work/a"
        assert metadata[SCOPED_KEYS[1]][WORKSPACE_SCOPE_METADATA_KEY]["project_path"] == "/work/b"
        media = store.load(LONG_KEY.replace("long", "media"))
        assert media is not None and MEDIA_REFERENCE in media.messages[-1]["content"]
        interrupted = store.load(INTERRUPTED_KEY)
        assert interrupted is not None
        assert interrupted.metadata["runtime_checkpoint"]["phase"] == "awaiting_tools"
        assert interrupted.provider_state is not None
        page = store.display_page(LONG_KEY, limit=PAGE_LIMIT)
        assert page["before_cursor"] is True
        assert page["events"][-1]["text"] == "older-row"

        current = store.load(LONG_KEY)
        assert current is not None
        current.add_message("user", "later-turn")
        store.save(current)
        store.append_display_event(LONG_KEY, {"event": "user", "text": "later-row"})
        updated = store.display_page(LONG_KEY, limit=PAGE_LIMIT)
        assert updated["events"][-1]["text"] == "later-row"
        assert len(store.load(LONG_KEY).messages) == 401
    finally:
        store.close()

    later = backup_history(destination, root / "candidate" / "after-later.sqlite")
    assert later.integrity == "ok"
    assert later.mode == 0o600
    assert later.required_free_bytes == later.bytes
    early_store = SqliteSessionStore(root / "candidate" / "before-later.sqlite")
    later_store = SqliteSessionStore(root / "candidate" / "after-later.sqlite")
    try:
        assert len(early_store.load(LONG_KEY).messages) == 400
        assert early_store.display_page(LONG_KEY, limit=1)["events"][-1]["text"] == "older-row"
        assert later_store.load(LONG_KEY).messages[-1]["content"] == "later-turn"
        assert later_store.display_page(LONG_KEY, limit=1)["events"][-1]["text"] == "later-row"
    finally:
        early_store.close()
        later_store.close()

    returned_root = root / "returned" / "sessions"
    export_dir = returned_root / sessions.name
    export_dir.mkdir(parents=True)
    marker = export_dir / ".workspace"
    marker.write_text((sessions / ".workspace").read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(marker, 0o600)
    exported = export_history(destination, export_dir, root / "returned" / "webui")
    assert exported.sessions >= 8

    manager = SessionManager(root / "workspace-moved", sessions_root=returned_root)
    assert manager.sessions_dir == export_dir
    assert manager.get_or_create(LONG_KEY).messages[-1]["content"] == "later-turn"
    restored = manager.get_or_create(INTERRUPTED_KEY)
    assert restored.provider_state is not None
    assert restored.metadata["runtime_checkpoint"]["phase"] == "awaiting_tools"

    coordinator = RecoveryCoordinator(manager, MessageBus())
    with (
        patch("nanobot.webui.transcript.get_webui_dir", lambda: root / "returned" / "webui"),
        patch("nanobot.webui.session_list_index.get_webui_dir", lambda: root / "returned" / "webui"),
    ):
        await coordinator.scan()
        page = build_webui_thread_response(LONG_KEY, limit=PAGE_LIMIT, direction="latest")
    confirmed = manager.get_or_create(INTERRUPTED_KEY)
    assert confirmed.metadata[RECOVERY_METADATA_KEY]["status"] == "awaiting_user"
    assert confirmed.metadata[RECOVERY_METADATA_KEY]["reason"] == "tool_state_unknown"
    assert confirmed.provider_state is None
    assert any(message.get("_recovery_interrupted") is True for message in confirmed.messages)
    events = page["events"] if isinstance(page, dict) else []
    assert events[-1]["text"] == "later-row"
    assert page["page"]["before_cursor"]
    assert _hashes(root) == before
