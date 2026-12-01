"""Opt-in SQLite history candidate.

The gateway keeps using JSONL until a later decision selects this store.
One process holds the writer lock. Readers in that process use the same
connection. A database left mid-import does not open.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from filelock import FileLock, Timeout

from nanobot.providers.base import ProviderConversationState
from nanobot.session.manager import JsonlSessionStore, Session

SCHEMA_VERSION = 1
_IMPORT_ID = 1


class SqliteHistoryError(RuntimeError):
    """The candidate refused to read or change a history database."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class ImportReport:
    """Audit of one import attempt. Sources are never modified."""

    status: str
    imported: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()
    details: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class BackupReport:
    """Consistent copy taken while the history writer is stopped."""

    integrity: str
    bytes: int
    required_free_bytes: int
    elapsed_ms: float
    mode: int
    uid: int
    gid: int


@dataclass(frozen=True)
class ExportReport:
    """JSONL written for the previous runtime. The candidate database is unchanged."""

    sessions: int
    display_files: int
    bytes: int
    elapsed_ms: float


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _lock(path: Path) -> FileLock:
    return FileLock(str(path.with_name(path.name + ".writer.lock")), timeout=0)


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    os.chmod(path, 0o600)
    return connection


def _version(connection: sqlite3.Connection) -> int:
    row = connection.execute("PRAGMA user_version").fetchone()
    return int(row[0]) if row is not None else 0


def _require_known_version(connection: sqlite3.Connection) -> int:
    version = _version(connection)
    if version not in (0, SCHEMA_VERSION):
        raise SqliteHistoryError(f"unsupported schema version {version}")
    return version


def _create_schema(connection: sqlite3.Connection) -> None:
    if _version(connection) != 0:
        raise SqliteHistoryError("refusing to change an existing schema")
    connection.executescript(
        """
        CREATE TABLE sessions (
            key TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            last_archived INTEGER NOT NULL,
            provider_state_json TEXT,
            checkpoint_json TEXT,
            message_count INTEGER NOT NULL
        );
        CREATE TABLE messages (
            session_key TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            body_json TEXT NOT NULL,
            PRIMARY KEY (session_key, ordinal)
        );
        CREATE TABLE display_events (
            session_key TEXT NOT NULL,
            origin TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            body_json TEXT NOT NULL,
            PRIMARY KEY (session_key, origin, ordinal)
        );
        CREATE TABLE import_files (
            path TEXT PRIMARY KEY,
            digest TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            detail TEXT NOT NULL
        );
        CREATE TABLE import_run (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            status TEXT NOT NULL,
            detail TEXT NOT NULL
        );
        """
    )
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    connection.execute(
        "INSERT INTO import_run (id, status, detail) VALUES (?, 'partial', '')",
        (_IMPORT_ID,),
    )


def _run_status(connection: sqlite3.Connection) -> str | None:
    row = connection.execute(
        "SELECT status FROM import_run WHERE id = ?",
        (_IMPORT_ID,),
    ).fetchone()
    return str(row["status"]) if row is not None else None


def _set_status(connection: sqlite3.Connection, status: str, detail: str = "") -> None:
    connection.execute(
        "UPDATE import_run SET status = ?, detail = ? WHERE id = ?",
        (status, detail, _IMPORT_ID),
    )


def _as_dict(value: object) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return cast(dict[str, Any], value)
    return None


def _json_line(line: str) -> dict[str, Any] | None:
    try:
        value: object = json.loads(line)
    except json.JSONDecodeError:
        return None
    return _as_dict(value)


def _parse_session_file(path: Path) -> dict[str, Any]:
    """Recover the same records the JSONL loader keeps."""
    key = JsonlSessionStore.decode_storage_key(path.stem)
    metadata: dict[str, Any] = {}
    created_at = datetime.now().isoformat()
    updated_at = created_at
    last_archived = 0
    provider: dict[str, Any] | None = None
    messages: list[dict[str, Any]] = []
    skipped = 0
    if key is None or JsonlSessionStore.storage_key(key) != path.stem:
        return {"role": "unknown", "skipped": 0}
    with path.open(encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            record = _json_line(line)
            if record is None:
                skipped += 1
                continue
            record_type = record.get("_type")
            if record_type == "metadata":
                loaded_metadata = _as_dict(record.get("metadata"))
                if loaded_metadata is not None:
                    metadata = loaded_metadata
                stored_key = record.get("key")
                if isinstance(stored_key, str) and stored_key:
                    key = stored_key
                created = record.get("created_at")
                updated = record.get("updated_at")
                if isinstance(created, str):
                    created_at = created
                if isinstance(updated, str):
                    updated_at = updated
                archived = record.get("last_archived", record.get("last_consolidated"))
                if isinstance(archived, int):
                    last_archived = archived
            elif record_type == "provider_state":
                state = _as_dict(record.get("state"))
                if state is not None:
                    provider = state
            else:
                messages.append(record)
    return {
        "role": "session",
        "key": key,
        "metadata": metadata,
        "created_at": created_at,
        "updated_at": updated_at,
        "last_archived": last_archived,
        "provider": provider,
        "messages": messages,
        "skipped": skipped,
    }


def _replace_session(connection: sqlite3.Connection, parsed: dict[str, Any]) -> None:
    key = str(parsed["key"])
    messages = parsed["messages"]
    metadata = dict(parsed["metadata"])
    metadata.pop("runtime_checkpoint", None)
    connection.execute("DELETE FROM messages WHERE session_key = ?", (key,))
    connection.execute(
        """
        INSERT INTO sessions (
            key, created_at, updated_at, metadata_json, last_archived,
            provider_state_json, checkpoint_json, message_count
        ) VALUES (?, ?, ?, ?, ?, ?, NULL, ?)
        ON CONFLICT(key) DO UPDATE SET
            created_at = excluded.created_at,
            updated_at = excluded.updated_at,
            metadata_json = excluded.metadata_json,
            last_archived = excluded.last_archived,
            provider_state_json = excluded.provider_state_json,
            checkpoint_json = NULL,
            message_count = excluded.message_count
        """,
        (
            key,
            parsed["created_at"],
            parsed["updated_at"],
            json.dumps(metadata, ensure_ascii=False),
            parsed["last_archived"],
            json.dumps(parsed["provider"], ensure_ascii=False) if parsed["provider"] else None,
            len(messages),
        ),
    )
    connection.executemany(
        "INSERT INTO messages (session_key, ordinal, body_json) VALUES (?, ?, ?)",
        (
            (key, index, json.dumps(body, ensure_ascii=False))
            for index, body in enumerate(messages)
        ),
    )


def _apply_checkpoint(connection: sqlite3.Connection, sessions_dir: Path, key: str) -> None:
    path = sessions_dir / f"{JsonlSessionStore.storage_key(key)}.checkpoint.json"
    if not path.is_file():
        return
    try:
        payload = _as_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return
    if payload is None:
        return
    row = connection.execute(
        "SELECT updated_at, message_count FROM sessions WHERE key = ?",
        (key,),
    ).fetchone()
    if row is None:
        return
    if (
        payload.get("base_updated_at") != row["updated_at"]
        or payload.get("base_message_count") != row["message_count"]
    ):
        return
    checkpoint = payload.get("checkpoint")
    provider = payload.get("provider_state")
    connection.execute(
        """
        UPDATE sessions
        SET checkpoint_json = ?, provider_state_json = COALESCE(?, provider_state_json)
        WHERE key = ?
        """,
        (
            json.dumps(checkpoint, ensure_ascii=False) if isinstance(checkpoint, dict) else None,
            json.dumps(provider, ensure_ascii=False) if isinstance(provider, dict) else None,
            key,
        ),
    )


def _known_keys(connection: sqlite3.Connection) -> dict[str, str]:
    rows = connection.execute("SELECT key FROM sessions").fetchall()
    return {JsonlSessionStore.safe_key(str(row["key"])): str(row["key"]) for row in rows}


def _import_display(
    connection: sqlite3.Connection,
    path: Path,
    *,
    stem: str,
    origin: str,
    keys: dict[str, str],
) -> str:
    key = keys.get(stem)
    if key is None:
        return "display-without-session"
    connection.execute(
        "DELETE FROM display_events WHERE session_key = ? AND origin = ?",
        (key, origin),
    )
    ordinal = 0
    with path.open(encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            record = _json_line(line)
            if record is None:
                continue
            connection.execute(
                """
                INSERT INTO display_events (session_key, origin, ordinal, body_json)
                VALUES (?, ?, ?, ?)
                """,
                (key, origin, ordinal, json.dumps(record, ensure_ascii=False)),
            )
            ordinal += 1
    return "imported"


def _record_file(
    connection: sqlite3.Connection,
    path: Path,
    *,
    role: str,
    status: str,
    detail: str,
) -> None:
    connection.execute(
        """
        INSERT INTO import_files (path, digest, role, status, detail)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(path) DO UPDATE SET
            digest = excluded.digest,
            role = excluded.role,
            status = excluded.status,
            detail = excluded.detail
        """,
        (str(path), _digest(path), role, status, detail),
    )


def _already_recorded(connection: sqlite3.Connection, path: Path) -> bool:
    row = connection.execute(
        "SELECT digest, status FROM import_files WHERE path = ?",
        (str(path),),
    ).fetchone()
    return (
        row is not None
        and row["status"] in {"imported", "preserved"}
        and row["digest"] == _digest(path)
    )


def _source_changed_after_complete(connection: sqlite3.Connection, files: list[Path]) -> Path | None:
    if _run_status(connection) != "complete":
        return None
    for path in files:
        row = connection.execute(
            "SELECT digest FROM import_files WHERE path = ?",
            (str(path),),
        ).fetchone()
        if row is not None and row["digest"] != _digest(path):
            return path
    return None


def _candidate_files(sessions_dir: Path, webui_dir: Path) -> list[Path]:
    files: list[Path] = []
    if sessions_dir.is_dir():
        files.extend(sorted(sessions_dir.glob("*.jsonl")))
        conflicts = sessions_dir / ".migration-conflicts"
        if conflicts.is_dir():
            files.extend(sorted(conflicts.glob("*.jsonl")))
        files.extend(sorted(sessions_dir.glob("*.checkpoint.json")))
    if webui_dir.is_dir():
        files.extend(sorted(webui_dir.glob("*.jsonl")))
        files.extend(sorted(webui_dir.glob("*.json")))
        files.extend(sorted(webui_dir.glob("*.segments/*.jsonl")))
    return files


def import_history(
    *,
    sessions_dir: Path,
    webui_dir: Path,
    destination: Path,
    suspend_after: int | None = None,
) -> ImportReport:
    """Copy JSONL history into ``destination`` without modifying the sources.

    ``suspend_after`` stops before completion so a later call can resume.
    The database stays unreadable by :class:`SqliteSessionStore` until then.
    """
    lock = _lock(destination)
    try:
        lock.acquire()
    except Timeout as exc:
        raise SqliteHistoryError("history writer is already active") from exc
    imported: list[str] = []
    skipped: list[str] = []
    details: dict[str, str] = {}
    try:
        connection = _connect(destination)
        try:
            _require_known_version(connection)
            if _version(connection) == 0:
                _create_schema(connection)
            files = _candidate_files(sessions_dir, webui_dir)
            changed = _source_changed_after_complete(connection, files)
            if changed is not None:
                raise SqliteHistoryError(f"source changed after import: {changed.name}")
            if _run_status(connection) == "complete" and all(
                _already_recorded(connection, path) for path in files
            ):
                return ImportReport("complete", details={"repeat": "unchanged"})
            _set_status(connection, "partial")
            handled = 0
            for path in files:
                if suspend_after is not None and handled >= suspend_after:
                    return ImportReport("partial", tuple(imported), tuple(skipped), details)
                if _already_recorded(connection, path):
                    skipped.append(str(path))
                    handled += 1
                    continue
                connection.execute("BEGIN IMMEDIATE")
                try:
                    detail = _import_one(connection, path, sessions_dir)
                    _record_file(
                        connection,
                        path,
                        role=detail[0],
                        status="imported" if detail[0] in {"session", "display"} else "preserved",
                        detail=detail[1],
                    )
                    connection.execute("COMMIT")
                except Exception:
                    connection.execute("ROLLBACK")
                    raise
                details[str(path)] = detail[1]
                if detail[0] in {"session", "display"}:
                    imported.append(str(path))
                else:
                    skipped.append(str(path))
                handled += 1
            for row in connection.execute("SELECT key FROM sessions").fetchall():
                _apply_checkpoint(connection, sessions_dir, str(row["key"]))
            _set_status(connection, "complete")
            return ImportReport("complete", tuple(imported), tuple(skipped), details)
        finally:
            connection.close()
    finally:
        lock.release()


def _import_one(
    connection: sqlite3.Connection,
    path: Path,
    sessions_dir: Path,
) -> tuple[str, str]:
    if path.parent.name == ".migration-conflicts":
        return ("conflict", "preserved")
    if path.name.endswith(".checkpoint.json"):
        return ("checkpoint", "applied-with-session")
    if path.suffix == ".json":
        return ("legacy-display", "not-paged")
    if path.parent == sessions_dir:
        parsed = _parse_session_file(path)
        if parsed["role"] != "session":
            return ("unknown", "ignored-name")
        _replace_session(connection, parsed)
        detail = "recovered" if parsed["skipped"] else "imported"
        return ("session", detail)
    stem = path.name.removesuffix(".jsonl")
    origin = "active"
    if path.parent.name.endswith(".segments"):
        stem = path.parent.name.removesuffix(".segments")
        origin = path.stem
    detail = _import_display(
        connection,
        path,
        stem=stem,
        origin=origin,
        keys=_known_keys(connection),
    )
    return ("display", detail)


def _session_from_row(connection: sqlite3.Connection, row: sqlite3.Row) -> Session:
    messages = [
        json.loads(item["body_json"])
        for item in connection.execute(
            "SELECT body_json FROM messages WHERE session_key = ? ORDER BY ordinal",
            (row["key"],),
        )
    ]
    metadata = _as_dict(json.loads(row["metadata_json"])) or {}
    checkpoint = row["checkpoint_json"]
    if isinstance(checkpoint, str):
        loaded = _as_dict(json.loads(checkpoint))
        if loaded is not None:
            metadata["runtime_checkpoint"] = loaded
    provider = None
    if isinstance(row["provider_state_json"], str):
        provider = ProviderConversationState.from_private_record(
            json.loads(row["provider_state_json"])
        )
    created = datetime.fromisoformat(row["created_at"])
    updated = datetime.fromisoformat(row["updated_at"])
    return Session(
        key=row["key"],
        messages=messages,
        created_at=created,
        updated_at=updated,
        metadata=metadata,
        last_consolidated=int(row["last_archived"]),
        provider_state=provider,
    )


class SqliteSessionStore:
    """Read and write one completed candidate database."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = _lock(path)
        try:
            self._lock.acquire()
        except Timeout as exc:
            raise SqliteHistoryError("history writer is already active") from exc
        try:
            self._connection = _connect(path)
            _require_known_version(self._connection)
            version_ok = _version(self._connection) == SCHEMA_VERSION
            if not version_ok or _run_status(self._connection) != "complete":
                raise SqliteHistoryError("history import is incomplete")
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        connection = getattr(self, "_connection", None)
        if connection is not None:
            connection.close()
            self._connection = None
        if self._lock.is_locked:
            self._lock.release()

    def _db(self) -> sqlite3.Connection:
        connection = self._connection
        if connection is None:
            raise SqliteHistoryError("history store is closed")
        return connection

    def load(self, key: str) -> Session | None:
        row = self._db().execute(
            "SELECT * FROM sessions WHERE key = ?",
            (key,),
        ).fetchone()
        if row is None:
            return None
        return _session_from_row(self._db(), row)

    def read(self, key: str) -> dict[str, Any] | None:
        session = self.load(key)
        if session is None:
            return None
        return {
            "key": session.key,
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "metadata": session.metadata,
            "messages": session.messages,
        }

    def read_metadata(self, key: str) -> dict[str, Any] | None:
        row = self._db().execute(
            "SELECT key, created_at, updated_at, metadata_json FROM sessions WHERE key = ?",
            (key,),
        ).fetchone()
        if row is None:
            return None
        return {
            "key": row["key"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "metadata": _as_dict(json.loads(row["metadata_json"])) or {},
        }

    def save(self, session: Session, *, fsync: bool = False) -> None:
        del fsync
        connection = self._db()
        connection.execute("BEGIN IMMEDIATE")
        try:
            _replace_session(
                connection,
                {
                    "key": session.key,
                    "metadata": session.metadata,
                    "created_at": session.created_at.isoformat(),
                    "updated_at": session.updated_at.isoformat(),
                    "last_archived": session.last_archived,
                    "provider": (
                        session.provider_state.to_private_record()
                        if session.provider_state is not None
                        else None
                    ),
                    "messages": session.messages,
                },
            )
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise

    def save_runtime_checkpoint(self, session: Session) -> None:
        checkpoint = session.metadata.get("runtime_checkpoint")
        provider = (
            session.provider_state.to_private_record()
            if session.provider_state is not None
            else None
        )
        self._db().execute(
            """
            UPDATE sessions
            SET checkpoint_json = ?, provider_state_json = ?
            WHERE key = ?
            """,
            (
                json.dumps(checkpoint, ensure_ascii=False) if isinstance(checkpoint, dict) else None,
                json.dumps(provider, ensure_ascii=False) if provider is not None else None,
                session.key,
            ),
        )

    def update_metadata(self, key: str, updates: dict[str, Any], *, fsync: bool = False) -> bool:
        del fsync
        current = self.read_metadata(key)
        if current is None:
            return False
        metadata = dict(current["metadata"])
        metadata.update(updates)
        self._db().execute(
            "UPDATE sessions SET metadata_json = ? WHERE key = ?",
            (json.dumps(metadata, ensure_ascii=False), key),
        )
        return True

    def delete(self, key: str) -> bool:
        connection = self._db()
        connection.execute("DELETE FROM messages WHERE session_key = ?", (key,))
        connection.execute("DELETE FROM display_events WHERE session_key = ?", (key,))
        cursor = connection.execute("DELETE FROM sessions WHERE key = ?", (key,))
        return cursor.rowcount > 0

    def list_sessions(self) -> list[dict[str, Any]]:
        rows = self._db().execute(
            "SELECT key, created_at, updated_at, metadata_json FROM sessions ORDER BY updated_at DESC"
        ).fetchall()
        listed: list[dict[str, Any]] = []
        for row in rows:
            metadata = _as_dict(json.loads(row["metadata_json"])) or {}
            title = metadata.get("title")
            if not isinstance(title, str):
                title = ""
            listed.append(
                {
                    "key": row["key"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "title": title,
                    "preview": "",
                    "path": str(self.path),
                }
            )
        return listed

    def display_events(self, key: str) -> list[dict[str, Any]]:
        rows = self._db().execute(
            """
            SELECT body_json FROM display_events
            WHERE session_key = ?
            ORDER BY origin = 'active', origin, ordinal
            """,
            (key,),
        ).fetchall()
        return [json.loads(row["body_json"]) for row in rows]

    def display_page(self, key: str, *, limit: int) -> dict[str, Any]:
        """Return the latest display events and whether older rows remain."""
        if limit < 1:
            raise SqliteHistoryError("display page limit must be positive")
        events = self.display_events(key)
        older = max(0, len(events) - limit)
        return {"events": events[older:], "before_cursor": older > 0}

    def append_display_event(self, key: str, event: dict[str, Any]) -> None:
        """Append one visible event after import. This does not touch JSONL."""
        if self.load(key) is None:
            raise SqliteHistoryError(f"unknown session {key}")
        row = self._db().execute(
            """
            SELECT COALESCE(MAX(ordinal), -1) AS last_ordinal
            FROM display_events
            WHERE session_key = ? AND origin = 'active'
            """,
            (key,),
        ).fetchone()
        self._db().execute(
            """
            INSERT INTO display_events (session_key, origin, ordinal, body_json)
            VALUES (?, 'active', ?, ?)
            """,
            (key, int(row["last_ordinal"]) + 1, json.dumps(event, ensure_ascii=False)),
        )


def _acquire(path: Path) -> FileLock:
    lock = _lock(path)
    try:
        lock.acquire()
    except Timeout as exc:
        raise SqliteHistoryError("history writer is already active") from exc
    return lock


def _write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    temporary = path.with_name(f".{path.name}.export")
    temporary.write_text(text, encoding="utf-8")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)
    os.chmod(path, 0o600)


def backup_history(source: Path, destination: Path) -> BackupReport:
    """Copy a completed database with the SQLite backup API.

    The writer lock is taken with no wait. Call this only after the store
    process has closed the database. The copy is one file, so a live WAL is
    not part of the restored artifact.
    """
    if destination.exists():
        raise SqliteHistoryError("backup destination already exists")
    lock = _acquire(source)
    started = time.perf_counter()
    try:
        destination.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        source_connection = _connect(source)
        try:
            if _version(source_connection) != SCHEMA_VERSION:
                raise SqliteHistoryError("refusing to back up an unreadable history database")
            if _run_status(source_connection) != "complete":
                raise SqliteHistoryError("history import is incomplete")
            target = sqlite3.connect(destination)
            try:
                source_connection.backup(target)
            finally:
                target.close()
        finally:
            source_connection.close()
        os.chmod(destination, 0o600)
        source_stat = source.stat()
        os.chown(destination, source_stat.st_uid, source_stat.st_gid)
        check = sqlite3.connect(destination)
        try:
            integrity = str(check.execute("PRAGMA integrity_check").fetchone()[0])
            version = int(check.execute("PRAGMA user_version").fetchone()[0])
        finally:
            check.close()
        if integrity != "ok" or version != SCHEMA_VERSION:
            destination.unlink(missing_ok=True)
            raise SqliteHistoryError("backup failed integrity check")
        size = destination.stat().st_size
        info = destination.stat()
        return BackupReport(
            integrity=integrity,
            bytes=size,
            required_free_bytes=size,
            elapsed_ms=(time.perf_counter() - started) * 1000,
            mode=info.st_mode & 0o777,
            uid=info.st_uid,
            gid=info.st_gid,
        )
    finally:
        lock.release()


def _directory_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def export_history(database: Path, sessions_dir: Path, webui_dir: Path) -> ExportReport:
    """Write the candidate back into JSONL session files and WebUI transcripts.

    Session metadata keeps ``runtime_checkpoint`` so the previous runtime can
    see it without opening this database. Display segments use the same
    six-digit names the transcript reader already scans.
    """
    if any(sessions_dir.glob("*.jsonl")):
        raise SqliteHistoryError("export directory already has session files")
    lock = _acquire(database)
    started = time.perf_counter()
    sessions = 0
    display_files = 0
    try:
        connection = _connect(database)
        try:
            if _version(connection) != SCHEMA_VERSION or _run_status(connection) != "complete":
                raise SqliteHistoryError("history import is incomplete")
            rows = connection.execute("SELECT * FROM sessions ORDER BY key").fetchall()
            for row in rows:
                session = _session_from_row(connection, row)
                _write_private(sessions_dir / f"{JsonlSessionStore.storage_key(session.key)}.jsonl", _jsonl_text(session))
                checkpoint = _as_dict(session.metadata.get("runtime_checkpoint"))
                if checkpoint is not None:
                    _write_private(
                        sessions_dir / f"{JsonlSessionStore.storage_key(session.key)}.checkpoint.json",
                        json.dumps(_checkpoint_payload(session, checkpoint), ensure_ascii=False) + "\n",
                    )
                sessions += 1
            display_files = _export_display(connection, webui_dir)
        finally:
            connection.close()
    finally:
        lock.release()
    size = _directory_bytes(sessions_dir) + _directory_bytes(webui_dir)
    return ExportReport(
        sessions=sessions,
        display_files=display_files,
        bytes=size,
        elapsed_ms=(time.perf_counter() - started) * 1000,
    )


def _jsonl_text(session: Session) -> str:
    metadata_line = {
        "_type": "metadata",
        "key": session.key,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "metadata": session.metadata,
        "last_archived": session.last_archived,
        "last_consolidated": session.last_consolidated,
    }
    lines = [json.dumps(metadata_line, ensure_ascii=False)]
    if session.provider_state is not None:
        lines.append(
            json.dumps(
                {"_type": "provider_state", "state": session.provider_state.to_private_record()},
                ensure_ascii=False,
            )
        )
    lines.extend(json.dumps(message, ensure_ascii=False) for message in session.messages)
    return "\n".join(lines) + "\n"


def _checkpoint_payload(session: Session, checkpoint: dict[str, Any]) -> dict[str, Any]:
    return {
        "version": 1,
        "session_key": session.key,
        "base_updated_at": session.updated_at.isoformat(),
        "base_message_count": len(session.messages),
        "checkpoint": checkpoint,
        "provider_state": (
            session.provider_state.to_private_record() if session.provider_state is not None else None
        ),
    }


def _export_display(connection: sqlite3.Connection, webui_dir: Path) -> int:
    grouped: dict[tuple[str, str], list[str]] = {}
    rows = connection.execute(
        """
        SELECT session_key, origin, body_json FROM display_events
        ORDER BY session_key, origin = 'active', origin, ordinal
        """
    ).fetchall()
    for row in rows:
        grouped.setdefault((str(row["session_key"]), str(row["origin"])), []).append(
            str(row["body_json"])
        )
    written = 0
    for (key, origin), bodies in grouped.items():
        stem = JsonlSessionStore.safe_key(key)
        if origin == "active":
            path = webui_dir / f"{stem}.jsonl"
        elif len(origin) == 6 and origin.isdigit():
            path = webui_dir / f"{stem}.segments" / f"{origin}.jsonl"
        else:
            continue
        _write_private(path, "\n".join(bodies) + "\n")
        written += 1
    return written


def candidate_is_active(path: Path) -> bool:
    """Return whether a completed candidate can be opened."""
    if not path.is_file():
        return False
    try:
        store = SqliteSessionStore(path)
    except SqliteHistoryError:
        return False
    store.close()
    return True
