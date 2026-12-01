"""Disposable JSONL baseline for the SQLite comparison.

The tree is rebuilt from this module. Timings are not part of the contract
this module returns; the plan records a measured ceiling separately.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any
from unittest.mock import patch

from nanobot.providers.base import ProviderConversationState
from nanobot.security.workspace_access import WORKSPACE_SCOPE_METADATA_KEY
from nanobot.session.manager import JsonlSessionStore, SessionManager
from nanobot.session.recovery import restore_runtime_checkpoint
from nanobot.webui.session_list_index import list_webui_sessions
from nanobot.webui.transcript import append_transcript_object, build_webui_thread_response

LONG_MESSAGE_COUNT = 400
SEGMENT_TURN_COUNT = 30
SEGMENT_TEXT_CHARS = 80_000
PAGE_LIMIT = 20
MEDIA_REFERENCE = "media/baseline-note.png"

SCOPED_KEYS = ("websocket:project-a", "websocket:project-b")
LONG_KEY = "websocket:long"
INTERRUPTED_KEY = "websocket:interrupted"
MALFORMED_KEY = "websocket:malformed"
CONFLICT_KEY = "websocket:conflict"
PRIVATE_KIND_KEY = "websocket:private-kind"


def _scope(path: str) -> dict[str, str]:
    return {"project_path": path, "path": path, "access_mode": "read"}


def _awaiting_tools_checkpoint() -> dict[str, Any]:
    call = {
        "id": "call-baseline",
        "function": {"name": "read_file", "arguments": "{}"},
    }
    return {
        "phase": "awaiting_tools",
        "assistant_message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [call],
        },
        "completed_tool_results": [],
        "pending_tool_calls": [call],
    }


def _write_session(
    manager: SessionManager,
    key: str,
    messages: list[tuple[str, str]],
    *,
    metadata: dict[str, Any] | None = None,
) -> None:
    session = manager.get_or_create(key)
    if metadata:
        session.metadata.update(metadata)
    for role, content in messages:
        session.add_message(role, content)
    manager.save(session)


def _segmented_transcript(key: str, chat_id: str) -> None:
    text = "n" * SEGMENT_TEXT_CHARS
    for index in range(SEGMENT_TURN_COUNT):
        created = 1_700_000_000_000 + index
        append_transcript_object(
            key,
            {
                "event": "user",
                "chat_id": chat_id,
                "text": text,
                "created_at_ms": created,
            },
        )
        append_transcript_object(
            key,
            {
                "event": "message",
                "chat_id": chat_id,
                "kind": "answer",
                "text": f"turn-{index}",
                "created_at_ms": created + 1,
            },
        )
        append_transcript_object(key, {"event": "turn_end", "chat_id": chat_id})
    append_transcript_object(
        key,
        {
            "event": "user",
            "chat_id": chat_id,
            "text": "with-media",
            "media_paths": [MEDIA_REFERENCE],
            "created_at_ms": 1_700_000_090_000,
        },
    )
    append_transcript_object(
        key,
        {
            "event": "message",
            "chat_id": chat_id,
            "kind": "legacy_notice",
            "text": "older-row",
            "created_at_ms": 1_700_000_090_001,
        },
    )


def _plant_import_edges(manager: SessionManager, workspace: Path) -> None:
    malformed = manager._get_session_path(MALFORMED_KEY)  # pyright: ignore[reportPrivateUsage]
    malformed.write_text(
        "{not-json\n"
        + json.dumps({"role": "user", "content": "recovered-row"})
        + "\n",
        encoding="utf-8",
    )
    (manager.sessions_dir / "!!!.jsonl").write_text("{}\n", encoding="utf-8")

    legacy_dir = workspace / "sessions"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    legacy = legacy_dir / f"{JsonlSessionStore.storage_key(CONFLICT_KEY)}.jsonl"
    legacy.write_text(
        json.dumps(
            {
                "_type": "metadata",
                "key": CONFLICT_KEY,
                "created_at": "2026-01-01T00:00:00",
                "updated_at": "2099-01-01T00:00:00",
                "metadata": {},
                "last_consolidated": 0,
            }
        )
        + "\n"
        + json.dumps({"role": "user", "content": "newer-origin"})
        + "\n",
        encoding="utf-8",
    )


def _inventory(
    workspace: Path,
    sessions_root: Path,
    webui: Path,
    *,
    copied_id_differs: bool,
    moved_same_namespace: bool,
) -> dict[str, Any]:
    manager = SessionManager(workspace, sessions_root=sessions_root)
    rows = manager.list_sessions()
    visible = list_webui_sessions(manager)
    long_session = manager.get_or_create(LONG_KEY)
    malformed = manager.get_or_create(MALFORMED_KEY)
    page = build_webui_thread_response(LONG_KEY, limit=PAGE_LIMIT, direction="latest")
    events = page["events"] if isinstance(page, dict) else []
    segment_files = sorted(path.name for path in webui.glob("*.segments/*.jsonl"))
    conflicts = list((manager.sessions_dir / ".migration-conflicts").glob("*.jsonl"))
    interrupted = manager.get_or_create(INTERRUPTED_KEY)
    checkpoint = interrupted.metadata.get("runtime_checkpoint")
    media_reference_kept = any(
        MEDIA_REFERENCE in path.read_text(encoding="utf-8")
        for path in webui.rglob("*.jsonl")
    )
    return {
        "workspace_id_matches_namespace": (
            (workspace / ".nanobot" / "workspace-id").read_text(encoding="utf-8").strip()
            == manager.sessions_dir.name
        ),
        "copied_workspace_id_differs": copied_id_differs,
        "moved_workspace_keeps_namespace": moved_same_namespace,
        "model_session_count": len(rows),
        "model_keys": sorted(str(row["key"]) for row in rows),
        "visible_session_count": len(visible),
        "long_message_count": len(long_session.messages),
        "malformed_recovered_messages": len(malformed.messages),
        "segment_files": segment_files,
        "conflict_files": len(conflicts),
        "page_event_count": len(events) if isinstance(events, list) else 0,
        "page_has_older_cursor": bool(page and page.get("page", {}).get("before_cursor")),
        "checkpoint_phase": checkpoint.get("phase") if isinstance(checkpoint, dict) else None,
        "checkpoint_has_provider_state": interrupted.provider_state is not None,
        "media_reference_kept": media_reference_kept,
        "legacy_notice_kept": any(
            isinstance(event, dict) and event.get("text") == "older-row" for event in events
        ),
        "sessions_bytes": _tree_bytes(sessions_root),
        "webui_bytes": _tree_bytes(webui),
        "unknown_file_ignored": "!!!.jsonl"
        not in {Path(str(row.get("path", ""))).name for row in rows},
    }


def _tree_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def build_comparison_tree(root: Path) -> dict[str, Any]:
    """Create the preserved baseline under ``root`` and return a content-free inventory."""
    root.mkdir(parents=True)
    data = root / "data"
    webui = data / "webui"
    sessions_root = data / "sessions"
    workspace = root / "workspace"
    webui.mkdir(parents=True)

    with (
        patch("nanobot.webui.transcript.get_webui_dir", lambda: webui),
        patch("nanobot.webui.session_list_index.get_webui_dir", lambda: webui),
    ):
        empty_workspace = root / "empty-workspace"
        SessionManager(empty_workspace, sessions_root=data / "empty-sessions")

        manager = SessionManager(workspace, sessions_root=sessions_root)
        _write_session(
            manager,
            SCOPED_KEYS[0],
            [("user", "scope-a")],
            metadata={WORKSPACE_SCOPE_METADATA_KEY: _scope("/work/a")},
        )
        _write_session(
            manager,
            SCOPED_KEYS[1],
            [("user", "scope-b")],
            metadata={WORKSPACE_SCOPE_METADATA_KEY: _scope("/work/b")},
        )
        _write_session(
            manager,
            LONG_KEY,
            [("user", f"m{index}") for index in range(LONG_MESSAGE_COUNT)],
            metadata={"title": "long"},
        )
        _write_session(
            manager,
            LONG_KEY.replace("long", "media"),
            [("user", f"[image: {MEDIA_REFERENCE}]")],
        )
        _write_session(manager, CONFLICT_KEY, [("user", "canonical-older")])
        _write_session(
            manager,
            PRIVATE_KIND_KEY,
            [("user", "hidden-kind")],
            metadata={"session_type": "unregistered-baseline"},
        )
        interrupted = manager.get_or_create(INTERRUPTED_KEY)
        interrupted.add_message("user", "stopped")
        interrupted.metadata["runtime_checkpoint"] = _awaiting_tools_checkpoint()
        interrupted.provider_state = ProviderConversationState(
            kind="openai_responses",
            provider="openai:baseline",
            model="baseline-model",
            version=1,
            payload={"response_id": "baseline-private"},
        )
        manager.save(interrupted)
        manager.save_runtime_checkpoint(interrupted)
        _segmented_transcript(LONG_KEY, "long")
        _plant_import_edges(manager, workspace)

        reloaded = SessionManager(workspace, sessions_root=sessions_root)
        moved = root / "workspace-moved"
        copied = root / "workspace-copied"
        shutil.copytree(workspace, copied)
        workspace.rename(moved)
        moved_manager = SessionManager(moved, sessions_root=sessions_root)
        copied_manager = SessionManager(copied, sessions_root=sessions_root)
        inventory = _inventory(
            moved,
            sessions_root,
            webui,
            copied_id_differs=copied_manager.sessions_dir != moved_manager.sessions_dir,
            moved_same_namespace=moved_manager.sessions_dir == reloaded.sessions_dir,
        )
        inventory["empty_session_files"] = sum(
            1 for path in (data / "empty-sessions").rglob("*.jsonl")
        )
        inventory["copied_session_messages"] = len(
            copied_manager.get_or_create(LONG_KEY).messages
        )
    return inventory


def measure_comparison_tree(root: Path) -> dict[str, float]:
    """Time the JSONL path on a copy so the preserved tree stays unchanged.

    The original workspace path is moved aside while the copy opens. Both
    paths existing would isolate the copy as a new workspace and drop history.
    """
    source = root / "workspace-moved"
    sessions_root = root / "data" / "sessions"
    webui = root / "data" / "webui"
    scratch = root / "measure"
    if scratch.exists():
        shutil.rmtree(scratch)
    workspace = scratch / "workspace"
    measured_sessions = scratch / "sessions"
    shutil.copytree(source, workspace)
    shutil.copytree(sessions_root, measured_sessions)
    measured_webui = scratch / "webui"
    shutil.copytree(webui, measured_webui)
    hidden = root / "workspace-moved.aside"
    source.rename(hidden)

    def elapsed(action) -> float:
        started = time.perf_counter()
        action()
        return time.perf_counter() - started

    timings: dict[str, float] = {}
    try:
        with (
            patch("nanobot.webui.transcript.get_webui_dir", lambda: measured_webui),
            patch("nanobot.webui.session_list_index.get_webui_dir", lambda: measured_webui),
        ):
            holder: dict[str, SessionManager] = {}

            def start() -> None:
                holder["manager"] = SessionManager(workspace, sessions_root=measured_sessions)

            timings["start_s"] = elapsed(start)
            manager = holder["manager"]
            timings["list_s"] = elapsed(
                lambda: (manager.list_sessions(), list_webui_sessions(manager))
            )
            opened: dict[str, Any] = {}

            def open_long() -> None:
                opened["session"] = manager.get_or_create(LONG_KEY)

            timings["open_s"] = elapsed(open_long)
            timings["page_s"] = elapsed(
                lambda: build_webui_thread_response(
                    LONG_KEY, limit=PAGE_LIMIT, direction="latest"
                )
            )
            session = opened["session"]
            session.metadata["runtime_checkpoint"] = _awaiting_tools_checkpoint()

            def save_checkpoint() -> None:
                manager.save_runtime_checkpoint(session)

            timings["checkpoint_s"] = elapsed(save_checkpoint)

            def resume() -> None:
                restored = SessionManager(
                    workspace, sessions_root=measured_sessions
                ).get_or_create(INTERRUPTED_KEY)
                if not restore_runtime_checkpoint(restored):
                    raise RuntimeError("baseline checkpoint did not resume")

            timings["resume_s"] = elapsed(resume)
    finally:
        if hidden.exists() and not source.exists():
            hidden.rename(source)
    timings["disk_bytes"] = float(_tree_bytes(scratch))
    return timings
