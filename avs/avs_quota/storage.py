"""Local private SQLite history storage, transition analysis, and defensive row validation."""

from __future__ import annotations

import math
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, Sequence

from .models import (
    SOURCE_SPECS,
    WINDOW_DURATION_SECONDS,
    AgyCollectionOutcome,
    OpenClawCollectionOutcome,
    QuotaManagerError,
    RecordedEntryResult,
    SecurityViolationError,
    StoredSnapshot,
    TransitionInfo,
    ValidatedSnapshotInput,
    ValidationError,
)
from .security import (
    DEFAULT_DB_PATH,
    ensure_private_directory,
    harden_private_file,
    resolve_confined_path,
    validate_pool_id,
    validate_safe_note,
)
from .time_utils import format_iso_utc, parse_iso_utc, to_epoch_ms, utc_now

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS quota_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recorded_at_ms INTEGER NOT NULL,
    observed_at TEXT NOT NULL,
    observed_at_ms INTEGER NOT NULL,
    source TEXT NOT NULL,
    shared_pool_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('live_agy', 'live_openclaw', 'manual')),
    window TEXT NOT NULL CHECK (window IN ('5h', 'daily', 'weekly', 'monthly')),
    record_state TEXT NOT NULL CHECK (record_state IN ('ok', 'malformed', 'error')),
    remaining_pct REAL CHECK (remaining_pct IS NULL OR (remaining_pct >= 0.0 AND remaining_pct <= 100.0)),
    reset_at TEXT,
    error_code TEXT,
    note TEXT
);

CREATE INDEX IF NOT EXISTS idx_snapshots_source_window_obs
    ON quota_snapshots (source, window, observed_at_ms DESC, id DESC);

CREATE INDEX IF NOT EXISTS idx_snapshots_recorded
    ON quota_snapshots (recorded_at_ms DESC, id DESC);
"""

_SELECT_COLUMNS = """
id, batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
source, shared_pool_id, origin, window, record_state, remaining_pct,
reset_at, error_code, note
"""


def compute_window_transition(
    prev_ok: StoredSnapshot | None,
    curr_ok: StoredSnapshot,
) -> TransitionInfo:
    """Determine same-window delta or window reset between two valid snapshots."""
    if curr_ok.record_state != "ok" or curr_ok.remaining_pct is None:
        return TransitionInfo(
            has_previous=prev_ok is not None,
            same_window=None,
            reset_occurred=False,
            reset_reason=None,
            before_pct=prev_ok.remaining_pct if prev_ok else None,
            after_pct=None,
            same_window_delta_pct=None,
            before_observed_at=prev_ok.observed_at if prev_ok else None,
            before_reset_at=prev_ok.reset_at if prev_ok else None,
        )

    if prev_ok is None or prev_ok.record_state != "ok" or prev_ok.remaining_pct is None:
        return TransitionInfo(
            has_previous=False,
            same_window=None,
            reset_occurred=False,
            reset_reason=None,
            before_pct=None,
            after_pct=curr_ok.remaining_pct,
            same_window_delta_pct=None,
            before_observed_at=None,
            before_reset_at=None,
        )

    curr_obs_dt = parse_iso_utc(curr_ok.observed_at, "curr.observed_at")
    prev_obs_dt = parse_iso_utc(prev_ok.observed_at, "prev.observed_at")
    prev_reset_dt = parse_iso_utc(prev_ok.reset_at, "prev.reset_at") if prev_ok.reset_at else None
    curr_reset_dt = parse_iso_utc(curr_ok.reset_at, "curr.reset_at") if curr_ok.reset_at else None

    reset_reason: str | None = None
    if prev_reset_dt is not None and curr_obs_dt >= prev_reset_dt:
        reset_reason = "passed_previous_reset_at"
    elif (
        prev_reset_dt is not None
        and curr_reset_dt is not None
        and (curr_reset_dt - prev_reset_dt).total_seconds() > 300.0
    ):
        reset_reason = "reset_schedule_advanced"
    elif (
        prev_reset_dt is not None
        and curr_reset_dt is None
        and curr_ok.remaining_pct >= 100.0 - 1e-6
        and prev_ok.remaining_pct < 100.0 - 1e-6
    ):
        reset_reason = "reset_to_full_unscheduled"
    elif (curr_obs_dt - prev_obs_dt).total_seconds() >= WINDOW_DURATION_SECONDS[curr_ok.window]:
        reset_reason = "window_duration_elapsed"
    elif curr_ok.remaining_pct > prev_ok.remaining_pct + 1e-6:
        reset_reason = "quota_replenished"

    if reset_reason is not None:
        return TransitionInfo(
            has_previous=True,
            same_window=False,
            reset_occurred=True,
            reset_reason=reset_reason,
            before_pct=prev_ok.remaining_pct,
            after_pct=curr_ok.remaining_pct,
            same_window_delta_pct=None,
            before_observed_at=prev_ok.observed_at,
            before_reset_at=prev_ok.reset_at,
        )

    delta = round(curr_ok.remaining_pct - prev_ok.remaining_pct, 4)
    return TransitionInfo(
        has_previous=True,
        same_window=True,
        reset_occurred=False,
        reset_reason=None,
        before_pct=prev_ok.remaining_pct,
        after_pct=curr_ok.remaining_pct,
        same_window_delta_pct=delta,
        before_observed_at=prev_ok.observed_at,
        before_reset_at=prev_ok.reset_at,
    )


class QuotaStorage:
    """Private confined SQLite store for quota snapshot history."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH, read_only: bool = False) -> None:
        self.db_path: Path = resolve_confined_path(db_path)
        self.read_only: bool = bool(read_only)
        if self.read_only:
            if self.db_path.exists() and self.db_path.is_dir():
                raise ValidationError("DB 경로가 디렉터리입니다.")
            return
        ensure_private_directory(self.db_path.parent)
        self._init_schema()
        harden_private_file(self.db_path)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if self.read_only:
            escaped = (
                str(self.db_path)
                .replace("%", "%25")
                .replace("?", "%3f")
                .replace("#", "%23")
            )
            uri = f"file:{escaped}?mode=ro"
            try:
                conn = sqlite3.connect(uri, uri=True, timeout=5.0)
            except sqlite3.Error as exc:
                raise QuotaManagerError("로컬 쿼터 DB를 읽기 전용으로 열 수 없습니다.") from exc
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA busy_timeout = 5000;")
                conn.execute("PRAGMA query_only = ON;")
                yield conn
            except sqlite3.Error as exc:
                raise QuotaManagerError("로컬 쿼터 DB 읽기 조회 중 오류가 발생했습니다.") from exc
            finally:
                conn.close()
            return

        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = DELETE;")
            conn.execute("PRAGMA busy_timeout = 5000;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
            harden_private_file(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'quota_snapshots'"
            ).fetchone()
            if row is None:
                for stmt in _SCHEMA_SQL.strip().split(";"):
                    sql = stmt.strip()
                    if sql:
                        conn.execute(sql)
                return

            existing_sql = str(row["sql"] or "")
            if "'live_openclaw'" not in existing_sql:
                conn.execute("DROP TABLE IF EXISTS quota_snapshots_v02_mig")
                conn.execute(
                    """
                    CREATE TABLE quota_snapshots_v02_mig (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        batch_id TEXT NOT NULL,
                        recorded_at TEXT NOT NULL,
                        recorded_at_ms INTEGER NOT NULL,
                        observed_at TEXT NOT NULL,
                        observed_at_ms INTEGER NOT NULL,
                        source TEXT NOT NULL,
                        shared_pool_id TEXT NOT NULL,
                        origin TEXT NOT NULL CHECK (origin IN ('live_agy', 'live_openclaw', 'manual')),
                        window TEXT NOT NULL CHECK (window IN ('5h', 'daily', 'weekly', 'monthly')),
                        record_state TEXT NOT NULL CHECK (record_state IN ('ok', 'malformed', 'error')),
                        remaining_pct REAL CHECK (remaining_pct IS NULL OR (remaining_pct >= 0.0 AND remaining_pct <= 100.0)),
                        reset_at TEXT,
                        error_code TEXT,
                        note TEXT
                    )
                    """
                )
                conn.execute(
                    f"""
                    INSERT INTO quota_snapshots_v02_mig ({_SELECT_COLUMNS})
                    SELECT {_SELECT_COLUMNS}
                    FROM quota_snapshots
                    ORDER BY id ASC
                    """
                )
                conn.execute("DROP TABLE quota_snapshots")
                conn.execute("ALTER TABLE quota_snapshots_v02_mig RENAME TO quota_snapshots")
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_snapshots_source_window_obs
                        ON quota_snapshots (source, window, observed_at_ms DESC, id DESC)
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_snapshots_recorded
                        ON quota_snapshots (recorded_at_ms DESC, id DESC)
                    """
                )

    def _row_to_snapshot(self, row: sqlite3.Row) -> StoredSnapshot:
        """Defensively validate every field loaded from SQLite against schema & security rules."""
        row_id = int(row["id"])
        batch_id = str(row["batch_id"] or "")
        raw_source = row["source"]
        raw_window = row["window"]
        raw_origin = row["origin"]
        raw_pool = row["shared_pool_id"]
        raw_state = row["record_state"]
        raw_pct = row["remaining_pct"]
        raw_obs = row["observed_at"]
        raw_obs_ms = row["observed_at_ms"]
        raw_rec = row["recorded_at"]
        raw_rec_ms = row["recorded_at_ms"]
        raw_reset = row["reset_at"]
        raw_err = row["error_code"]
        raw_note = row["note"]

        safe_source = raw_source if isinstance(raw_source, str) and raw_source in SOURCE_SPECS else "unknown_corrupted"
        safe_window = (
            raw_window
            if isinstance(raw_window, str) and raw_window in WINDOW_DURATION_SECONDS
            else "5h"
        )
        safe_origin = raw_origin if raw_origin in ("live_agy", "live_openclaw", "manual") else "manual"
        safe_pool = (
            SOURCE_SPECS[safe_source].default_pool_id
            if safe_source in SOURCE_SPECS
            else "pool_corrupted"
        )

        try:
            if safe_source not in SOURCE_SPECS:
                raise ValidationError("invalid source")
            if raw_window not in SOURCE_SPECS[safe_source].allowed_windows:
                raise ValidationError("disallowed window for source")
            if raw_origin not in SOURCE_SPECS[safe_source].allowed_origins:
                raise ValidationError("origin mismatch")
            if raw_state not in ("ok", "malformed", "error"):
                raise ValidationError("invalid record_state")

            pool_id = validate_pool_id(raw_pool)
            obs_dt = parse_iso_utc(raw_obs, "observed_at")
            rec_dt = parse_iso_utc(raw_rec, "recorded_at")
            if int(raw_obs_ms) != to_epoch_ms(obs_dt) or int(raw_rec_ms) != to_epoch_ms(rec_dt):
                raise ValidationError("epoch_ms mismatch")

            if raw_state == "ok":
                if isinstance(raw_pct, bool) or not isinstance(raw_pct, (int, float)):
                    raise ValidationError("missing remaining_pct")
                pct_val = float(raw_pct)
                if not math.isfinite(pct_val) or not (0.0 <= pct_val <= 100.0):
                    raise ValidationError("remaining_pct out of range")
                pct_val = round(pct_val, 4)
            else:
                if raw_pct is not None:
                    raise ValidationError("non-ok row must have null remaining_pct")
                pct_val = None

            reset_str: str | None = None
            if raw_reset is not None:
                reset_dt = parse_iso_utc(raw_reset, "reset_at")
                reset_str = format_iso_utc(reset_dt)

            safe_note = validate_safe_note(raw_note)
            err_str = str(raw_err)[:64] if raw_err is not None else None
            if err_str is not None and not err_str.replace("_", "").replace("-", "").isalnum():
                raise ValidationError("invalid error_code")

            return StoredSnapshot(
                id=row_id,
                batch_id=batch_id,
                recorded_at=format_iso_utc(rec_dt),
                recorded_at_ms=int(raw_rec_ms),
                observed_at=format_iso_utc(obs_dt),
                observed_at_ms=int(raw_obs_ms),
                source=safe_source,
                shared_pool_id=pool_id,
                origin=safe_origin,
                window=safe_window,
                record_state=raw_state,
                remaining_pct=pct_val,
                reset_at=reset_str,
                error_code=err_str,
                note=safe_note,
            )
        except (ValidationError, SecurityViolationError, TypeError, ValueError):
            fallback_obs = utc_now()
            return StoredSnapshot(
                id=row_id,
                batch_id=batch_id[:64],
                recorded_at=format_iso_utc(fallback_obs),
                recorded_at_ms=int(raw_rec_ms) if isinstance(raw_rec_ms, int) else to_epoch_ms(fallback_obs),
                observed_at=format_iso_utc(fallback_obs),
                observed_at_ms=int(raw_obs_ms) if isinstance(raw_obs_ms, int) else to_epoch_ms(fallback_obs),
                source=safe_source,
                shared_pool_id=safe_pool,
                origin=safe_origin,
                window=safe_window,
                record_state="malformed",
                remaining_pct=None,
                reset_at=None,
                error_code="db_row_corrupted",
                note=None,
            )

    def _find_previous_ok(
        self,
        conn: sqlite3.Connection,
        source: str,
        window: str,
        before_obs_ms: int,
        before_id: int,
    ) -> StoredSnapshot | None:
        row = conn.execute(
            f"""
            SELECT {_SELECT_COLUMNS}
            FROM quota_snapshots
            WHERE source = ? AND window = ? AND record_state = 'ok'
              AND (observed_at_ms < ? OR (observed_at_ms = ? AND id < ?))
            ORDER BY observed_at_ms DESC, id DESC
            LIMIT 1
            """,
            (source, window, before_obs_ms, before_obs_ms, before_id),
        ).fetchone()
        if row is None:
            return None
        parsed = self._row_to_snapshot(row)
        return parsed if parsed.record_state == "ok" else None

    def _require_writable(self) -> None:
        if self.read_only:
            raise SecurityViolationError("읽기 전용 DB 모드에서는 스냅샷을 저장할 수 없습니다.")

    def _fail_closed_observed_at(
        self,
        conn: sqlite3.Connection,
        source: str,
        window: str,
        rec_dt: datetime,
    ) -> tuple[str, int]:
        """Ensure fail-closed error/malformed markers sort after slightly clock-skewed prior ok rows."""
        rec_ms = to_epoch_ms(rec_dt)
        row = conn.execute(
            "SELECT MAX(observed_at_ms) AS max_ms FROM quota_snapshots WHERE source = ? AND window = ?",
            (source, window),
        ).fetchone()
        max_ms = row["max_ms"] if row is not None else None
        if isinstance(max_ms, int) and rec_ms < max_ms <= rec_ms + 60_000:
            sec, msec = divmod(max_ms, 1000)
            obs_dt = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=sec, milliseconds=msec)
            return format_iso_utc(obs_dt), max_ms
        return format_iso_utc(rec_dt), rec_ms

    def record_manual_snapshots(
        self,
        entries: Sequence[ValidatedSnapshotInput],
        recorded_now: datetime | None = None,
    ) -> list[RecordedEntryResult]:
        """Persist validated manual snapshots and return computed window transitions."""
        self._require_writable()
        if not entries:
            raise ValidationError("저장할 스냅샷이 없습니다.")

        rec_dt = recorded_now if recorded_now is not None else utc_now()
        rec_str = format_iso_utc(rec_dt)
        rec_ms = to_epoch_ms(rec_dt)
        batch_id = uuid.uuid4().hex[:16]

        results: list[RecordedEntryResult] = []
        with self._connect() as conn:
            for item in entries:
                obs_dt = parse_iso_utc(item.observed_at, "observed_at")
                obs_ms = to_epoch_ms(obs_dt)
                cur = conn.execute(
                    """
                    INSERT INTO quota_snapshots (
                        batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
                        source, shared_pool_id, origin, window, record_state,
                        remaining_pct, reset_at, error_code, note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ok', ?, ?, NULL, ?)
                    """,
                    (
                        batch_id,
                        rec_str,
                        rec_ms,
                        item.observed_at,
                        obs_ms,
                        item.source,
                        item.shared_pool_id,
                        item.origin,
                        item.window,
                        item.remaining_pct,
                        item.reset_at,
                        item.note,
                    ),
                )
                row_id = int(cur.lastrowid)
                row = conn.execute(
                    f"SELECT {_SELECT_COLUMNS} FROM quota_snapshots WHERE id = ?",
                    (row_id,),
                ).fetchone()
                snap = self._row_to_snapshot(row)
                prev_ok = self._find_previous_ok(conn, snap.source, snap.window, snap.observed_at_ms, snap.id)
                transition = compute_window_transition(prev_ok, snap)
                results.append(RecordedEntryResult(snapshot=snap, transition=transition))
        return results

    def record_agy_outcome(
        self,
        outcome: AgyCollectionOutcome,
        recorded_now: datetime | None = None,
    ) -> list[RecordedEntryResult]:
        """Persist a live agy collection result (valid metrics or fail-closed error/malformed markers)."""
        self._require_writable()
        rec_dt = recorded_now if recorded_now is not None else utc_now()
        rec_str = format_iso_utc(rec_dt)
        rec_ms = to_epoch_ms(rec_dt)
        obs_dt = parse_iso_utc(outcome.observed_at, "observed_at")
        obs_str = format_iso_utc(obs_dt)
        obs_ms = to_epoch_ms(obs_dt)
        batch_id = uuid.uuid4().hex[:16]

        rows_to_insert: list[tuple[str, str, str, str, float | None, str | None, str | None]] = []
        if outcome.ok:
            for metric in outcome.metrics:
                rows_to_insert.append(
                    (
                        metric.source,
                        metric.shared_pool_id,
                        metric.window,
                        "ok",
                        metric.remaining_pct,
                        metric.reset_at,
                        None,
                    )
                )
        else:
            state = "malformed" if outcome.record_state == "malformed" else "error"
            err_code = outcome.error_code or "agy_collection_failed"
            for source_id in ("agy_gemini", "agy_claude_gpt"):
                pool_id = SOURCE_SPECS[source_id].default_pool_id
                for window in ("5h", "weekly"):
                    rows_to_insert.append(
                        (source_id, pool_id, window, state, None, None, err_code)
                    )

        results: list[RecordedEntryResult] = []
        with self._connect() as conn:
            for source_id, pool_id, window, state, pct, reset_at, err_code in rows_to_insert:
                if outcome.ok:
                    row_obs_str, row_obs_ms = obs_str, obs_ms
                else:
                    row_obs_str, row_obs_ms = self._fail_closed_observed_at(conn, source_id, window, obs_dt)
                cur = conn.execute(
                    """
                    INSERT INTO quota_snapshots (
                        batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
                        source, shared_pool_id, origin, window, record_state,
                        remaining_pct, reset_at, error_code, note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'live_agy', ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        batch_id,
                        rec_str,
                        rec_ms,
                        row_obs_str,
                        row_obs_ms,
                        source_id,
                        pool_id,
                        window,
                        state,
                        pct,
                        reset_at,
                        err_code,
                    ),
                )
                row_id = int(cur.lastrowid)
                row = conn.execute(
                    f"SELECT {_SELECT_COLUMNS} FROM quota_snapshots WHERE id = ?",
                    (row_id,),
                ).fetchone()
                snap = self._row_to_snapshot(row)
                prev_ok = (
                    self._find_previous_ok(conn, snap.source, snap.window, snap.observed_at_ms, snap.id)
                    if snap.record_state == "ok"
                    else None
                )
                transition = compute_window_transition(prev_ok, snap)
                results.append(RecordedEntryResult(snapshot=snap, transition=transition))
        return results

    def record_openclaw_outcome(
        self,
        outcome: OpenClawCollectionOutcome,
        recorded_now: datetime | None = None,
    ) -> list[RecordedEntryResult]:
        """Persist OpenClaw collection outcomes with provider-level isolation and fail-closed markers."""
        self._require_writable()
        rec_dt = recorded_now if recorded_now is not None else parse_iso_utc(outcome.evaluated_at, "evaluated_at")
        rec_str = format_iso_utc(rec_dt)
        rec_ms = to_epoch_ms(rec_dt)
        batch_id = uuid.uuid4().hex[:16]

        expected_windows: dict[str, tuple[str, ...]] = {
            "openclaw_google": ("monthly",),
            "openclaw_openai": ("5h", "weekly"),
        }

        results: list[RecordedEntryResult] = []
        with self._connect() as conn:
            for prov in outcome.providers:
                if prov.ok:
                    obs_dt = parse_iso_utc(prov.observed_at, "observed_at")
                    obs_str = format_iso_utc(obs_dt)
                    obs_ms = to_epoch_ms(obs_dt)
                    pending_rows = [
                        (
                            metric.source,
                            metric.shared_pool_id,
                            metric.window,
                            "ok",
                            metric.remaining_pct,
                            metric.reset_at,
                            None,
                            obs_str,
                            obs_ms,
                        )
                        for metric in prov.metrics
                    ]
                else:
                    state = "malformed" if prov.record_state == "malformed" else "error"
                    err_code = prov.error_code or "openclaw_collection_failed"
                    pending_rows = []
                    for window in expected_windows.get(prov.source, ("monthly",)):
                        obs_str_w, obs_ms_w = self._fail_closed_observed_at(conn, prov.source, window, rec_dt)
                        pending_rows.append(
                            (
                                prov.source,
                                prov.shared_pool_id,
                                window,
                                state,
                                None,
                                None,
                                err_code,
                                obs_str_w,
                                obs_ms_w,
                            )
                        )

                for source_id, pool_id, window, state, pct, reset_at, err_code, row_obs_str, row_obs_ms in pending_rows:
                    cur = conn.execute(
                        """
                        INSERT INTO quota_snapshots (
                            batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
                            source, shared_pool_id, origin, window, record_state,
                            remaining_pct, reset_at, error_code, note
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'live_openclaw', ?, ?, ?, ?, ?, NULL)
                        """,
                        (
                            batch_id,
                            rec_str,
                            rec_ms,
                            row_obs_str,
                            row_obs_ms,
                            source_id,
                            pool_id,
                            window,
                            state,
                            pct,
                            reset_at,
                            err_code,
                        ),
                    )
                    row_id = int(cur.lastrowid)
                    row = conn.execute(
                        f"SELECT {_SELECT_COLUMNS} FROM quota_snapshots WHERE id = ?",
                        (row_id,),
                    ).fetchone()
                    snap = self._row_to_snapshot(row)
                    prev_ok = (
                        self._find_previous_ok(conn, snap.source, snap.window, snap.observed_at_ms, snap.id)
                        if snap.record_state == "ok"
                        else None
                    )
                    transition = compute_window_transition(prev_ok, snap)
                    results.append(RecordedEntryResult(snapshot=snap, transition=transition))
        return results

    def get_latest_by_source_window(
        self,
    ) -> dict[tuple[str, str], tuple[StoredSnapshot, TransitionInfo | None]]:
        """Fetch the latest snapshot per (source, window) and its transition from prior ok."""
        if self.read_only and not self.db_path.exists():
            return {}
        with self._connect() as conn:
            if self.read_only:
                tbl = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'quota_snapshots'"
                ).fetchone()
                if tbl is None:
                    return {}
            rows = conn.execute(
                f"""
                SELECT {_SELECT_COLUMNS}
                FROM quota_snapshots
                ORDER BY observed_at_ms DESC, id DESC
                """
            ).fetchall()

            latest_map: dict[tuple[str, str], StoredSnapshot] = {}
            for row in rows:
                snap = self._row_to_snapshot(row)
                key = (snap.source, snap.window)
                if key not in latest_map:
                    latest_map[key] = snap

            result: dict[tuple[str, str], tuple[StoredSnapshot, TransitionInfo | None]] = {}
            for key, latest_snap in latest_map.items():
                if latest_snap.record_state == "ok":
                    prev_ok = self._find_previous_ok(
                        conn,
                        latest_snap.source,
                        latest_snap.window,
                        latest_snap.observed_at_ms,
                        latest_snap.id,
                    )
                    transition: TransitionInfo | None = compute_window_transition(prev_ok, latest_snap)
                else:
                    transition = None
                result[key] = (latest_snap, transition)
            return result

    def get_history(
        self,
        source: str | None = None,
        window: str | None = None,
        limit: int = 20,
    ) -> list[StoredSnapshot]:
        """Query chronological snapshot history (newest first)."""
        if limit <= 0 or limit > 500:
            raise ValidationError("limit은 1 이상 500 이하여야 합니다.")
        if self.read_only and not self.db_path.exists():
            return []

        clauses: list[str] = []
        params: list[object] = []
        if source is not None:
            clauses.append("source = ?")
            params.append(source)
        if window is not None:
            clauses.append("window = ?")
            params.append(window)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT {_SELECT_COLUMNS}
            FROM quota_snapshots
            {where_sql}
            ORDER BY observed_at_ms DESC, id DESC
            LIMIT ?
        """
        params.append(limit)

        with self._connect() as conn:
            if self.read_only:
                tbl = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'quota_snapshots'"
                ).fetchone()
                if tbl is None:
                    return []
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [self._row_to_snapshot(row) for row in rows]
