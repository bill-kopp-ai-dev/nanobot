"""The JSONL comparison baseline stays repeatable and free of private content."""

from __future__ import annotations

import json
from pathlib import Path

from tests.session.comparison_baseline import (
    LONG_MESSAGE_COUNT,
    build_comparison_tree,
)


def test_comparison_baseline_inventory_is_repeatable(tmp_path: Path) -> None:
    first = build_comparison_tree(tmp_path / "one")
    second = build_comparison_tree(tmp_path / "two")
    assert first == second
    assert first["workspace_id_matches_namespace"] is True
    assert first["copied_workspace_id_differs"] is True
    assert first["moved_workspace_keeps_namespace"] is True
    assert first["long_message_count"] == LONG_MESSAGE_COUNT
    assert first["malformed_recovered_messages"] == 1
    assert first["conflict_files"] >= 1
    assert first["empty_session_files"] == 0
    assert first["copied_session_messages"] == 0
    assert first["segment_files"]
    assert first["page_event_count"] > 0
    assert first["page_has_older_cursor"] is True
    assert first["checkpoint_phase"] == "awaiting_tools"
    assert first["checkpoint_has_provider_state"] is True
    assert first["media_reference_kept"] is True
    assert first["legacy_notice_kept"] is True
    assert first["unknown_file_ignored"] is True
    assert "websocket:private-kind" in first["model_keys"]
    assert first["visible_session_count"] < first["model_session_count"]
    rendered = json.dumps(first)
    assert "baseline-private" not in rendered
    assert "newer-origin" not in rendered
    assert "scope-a" not in rendered
