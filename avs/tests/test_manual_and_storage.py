"""Unit tests for manual snapshots, SQLite persistence, window deltas, and resets."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import stat
import unittest

from avs_quota.agy_collector import parse_agy_usage_tab_output
from avs_quota.manual_snapshot import validate_manual_snapshot_input
from avs_quota.models import (
    AgyCollectionOutcome,
    OpenClawCollectionOutcome,
    OpenClawProviderOutcome,
    ParsedQuotaMetric,
    SecurityViolationError,
    ValidationError,
)
from avs_quota.pools import evaluate_all_sources
from avs_quota.storage import QuotaStorage
from avs_quota.time_utils import parse_iso_utc, to_epoch_ms
from tests.helpers import InProjectTempDir


class ManualSnapshotValidationTests(unittest.TestCase):
    def test_valid_manual_sources_and_multi_window(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        entries_openclaw = validate_manual_snapshot_input(
            "openclaw-google",
            [("monthly", "99%", "2027-01-01T00:00:00Z")],
            observed_at_raw="2026-12-17T01:00:00Z",
            note_raw="OpenClaw UI 조회",
            now_dt=now_dt,
        )
        self.assertEqual(entries_openclaw[0].source, "openclaw_google")
        self.assertEqual(entries_openclaw[0].shared_pool_id, "pool_openclaw_google")
        self.assertEqual(entries_openclaw[0].remaining_pct, 99.0)

        entries_codex = validate_manual_snapshot_input(
            "codex_chatgpt",
            [("5h", "69%", "2026-12-17T05:00:00Z"), ("weekly", 95, None)],
            now_dt=now_dt,
        )
        self.assertEqual(len(entries_codex), 2)
        self.assertEqual(entries_codex[0].shared_pool_id, "pool_codex_chatgpt")

        entries_gem_app = validate_manual_snapshot_input(
            "gemini_app",
            [("daily", "88.5%", None)],
            now_dt=now_dt,
        )
        self.assertEqual(entries_gem_app[0].shared_pool_id, "pool_gemini_app")

    def test_reject_invalid_manual_inputs(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")

        # Cannot manually enter live_agy or openclaw_openai sources
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input("agy_gemini", [("5h", "99%", None)], now_dt=now_dt)
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input("openclaw_openai", [("5h", "99%", None)], now_dt=now_dt)

        # Unknown source
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input("unknown_tool", [("5h", "99%", None)], now_dt=now_dt)

        # Duplicate windows
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input(
                "codex",
                [("5h", "80%", None), ("5h", "70%", None)],
                now_dt=now_dt,
            )

        # Bad percentages
        for bad_pct in ("-1%", "100.5%", "NaN", "1e2", True, "abc"):
            with self.subTest(bad_pct=bad_pct):
                with self.assertRaises(ValidationError):
                    validate_manual_snapshot_input(
                        "gemini_app",
                        [("daily", bad_pct, None)],
                        now_dt=now_dt,
                    )

        # reset_at <= observed_at
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input(
                "openclaw_google",
                [("monthly", "90%", "2026-12-17T01:00:00Z")],
                observed_at_raw="2026-12-17T01:00:00Z",
                now_dt=now_dt,
            )

        # Future observed_at (> now + 60s)
        with self.assertRaises(ValidationError):
            validate_manual_snapshot_input(
                "openclaw_google",
                [("monthly", "90%", None)],
                observed_at_raw="2026-12-17T01:35:00Z",
                now_dt=now_dt,
            )


class StorageTransitionAndResilienceTests(unittest.TestCase):
    def test_same_window_delta_and_fractional_timestamp_ordering(self) -> None:
        with InProjectTempDir() as tmpdir:
            db_path = tmpdir / "priv" / "quota.sqlite3"
            storage = QuotaStorage(db_path)

            self.assertEqual(stat.S_IMODE(db_path.parent.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(db_path.stat().st_mode), 0o600)

            t1 = parse_iso_utc("2026-12-17T01:00:00.500000Z")
            t2 = parse_iso_utc("2026-12-17T01:00:01Z")
            v1 = validate_manual_snapshot_input(
                "codex_chatgpt",
                [("5h", "98%", "2026-12-17T05:00:00Z")],
                observed_at_raw="2026-12-17T01:00:00.500000Z",
                now_dt=t2,
            )
            r1 = storage.record_manual_snapshots(v1, recorded_now=t1)
            self.assertFalse(r1[0].transition.has_previous)

            v2 = validate_manual_snapshot_input(
                "codex_chatgpt",
                [("5h", "92.5%", "2026-12-17T05:00:00Z")],
                observed_at_raw="2026-12-17T01:00:01Z",
                now_dt=t2,
            )
            r2 = storage.record_manual_snapshots(v2, recorded_now=t2)
            tr = r2[0].transition
            self.assertTrue(tr.has_previous)
            self.assertTrue(tr.same_window)
            self.assertFalse(tr.reset_occurred)
            self.assertEqual(tr.before_pct, 98.0)
            self.assertEqual(tr.after_pct, 92.5)
            self.assertEqual(tr.same_window_delta_pct, -5.5)

    def test_all_five_reset_detection_mechanisms(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "resets.sqlite3")

            # 1) Passed previous reset_at even when new pct is LOWER than old pct (20% -> 15%)
            s1 = validate_manual_snapshot_input(
                "codex",
                [("5h", "20%", "2026-12-17T02:00:00Z")],
                observed_at_raw="2026-12-17T01:00:00Z",
                now_dt=parse_iso_utc("2026-12-17T05:00:00Z"),
            )
            storage.record_manual_snapshots(s1)
            s2 = validate_manual_snapshot_input(
                "codex",
                [("5h", "15%", "2026-12-17T07:00:00Z")],
                observed_at_raw="2026-12-17T02:05:00Z",
                now_dt=parse_iso_utc("2026-12-17T05:00:00Z"),
            )
            r2 = storage.record_manual_snapshots(s2)[0]
            self.assertTrue(r2.transition.reset_occurred)
            self.assertFalse(r2.transition.same_window)
            self.assertEqual(r2.transition.reset_reason, "passed_previous_reset_at")
            self.assertIsNone(r2.transition.same_window_delta_pct)

            # 2) reset_schedule_advanced (>300s shift before old reset_at)
            s3 = validate_manual_snapshot_input(
                "codex",
                [("5h", "15%", "2026-12-17T12:00:00Z")],
                observed_at_raw="2026-12-17T02:10:00Z",
                now_dt=parse_iso_utc("2026-12-17T05:00:00Z"),
            )
            r3 = storage.record_manual_snapshots(s3)[0]
            self.assertTrue(r3.transition.reset_occurred)
            self.assertEqual(r3.transition.reset_reason, "reset_schedule_advanced")

            # 3) reset_to_full_unscheduled (prev had reset_at & <100%, curr is 100% with reset_at=None)
            s4 = validate_manual_snapshot_input(
                "codex",
                [("5h", "100%", None)],
                observed_at_raw="2026-12-17T02:15:00Z",
                now_dt=parse_iso_utc("2026-12-17T05:00:00Z"),
            )
            r4 = storage.record_manual_snapshots(s4)[0]
            self.assertTrue(r4.transition.reset_occurred)
            self.assertEqual(r4.transition.reset_reason, "reset_to_full_unscheduled")

            # 4) window_duration_elapsed (no reset_at, >= 5h elapsed)
            g1 = validate_manual_snapshot_input(
                "gemini_app",
                [("5h", "70%", None)],
                observed_at_raw="2026-12-17T01:00:00Z",
                now_dt=parse_iso_utc("2026-12-17T10:00:00Z"),
            )
            storage.record_manual_snapshots(g1)
            g2 = validate_manual_snapshot_input(
                "gemini_app",
                [("5h", "60%", None)],
                observed_at_raw="2026-12-17T06:00:00Z",
                now_dt=parse_iso_utc("2026-12-17T10:00:00Z"),
            )
            rg2 = storage.record_manual_snapshots(g2)[0]
            self.assertTrue(rg2.transition.reset_occurred)
            self.assertEqual(rg2.transition.reset_reason, "window_duration_elapsed")

            # 5) quota_replenished (within 5h, percentage went up)
            g3 = validate_manual_snapshot_input(
                "gemini_app",
                [("5h", "90%", None)],
                observed_at_raw="2026-12-17T06:30:00Z",
                now_dt=parse_iso_utc("2026-12-17T10:00:00Z"),
            )
            rg3 = storage.record_manual_snapshots(g3)[0]
            self.assertTrue(rg3.transition.reset_occurred)
            self.assertEqual(rg3.transition.reset_reason, "quota_replenished")

    def test_agy_recovery_after_transient_error(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "agy_recover.sqlite3")
            m1 = parse_agy_usage_tab_output(
                "Gemini Models\tWeekly Limit Remaining\t99%\t2026-12-20T00:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t98%\t2026-12-17T05:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t100%\t\n"
            )
            storage.record_agy_outcome(
                AgyCollectionOutcome(True, "ok", None, "2026-12-17T01:00:00Z", m1),
                recorded_now=parse_iso_utc("2026-12-17T01:00:00Z"),
            )
            # Transient error
            storage.record_agy_outcome(
                AgyCollectionOutcome(False, "error", "agy_timeout", "2026-12-17T01:05:00Z", []),
                recorded_now=parse_iso_utc("2026-12-17T01:05:00Z"),
            )
            latest_err = storage.get_latest_by_source_window()
            eval_err = {
                s.source: s
                for s in evaluate_all_sources(latest_err, parse_iso_utc("2026-12-17T01:06:00Z"))
            }
            self.assertEqual(eval_err["agy_gemini"].status, "unknown")
            self.assertFalse(eval_err["agy_gemini"].eligible)

            # Recovery
            m2 = parse_agy_usage_tab_output(
                "Gemini Models\tWeekly Limit Remaining\t99%\t2026-12-20T00:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t95%\t2026-12-17T05:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t100%\t\n"
            )
            res = storage.record_agy_outcome(
                AgyCollectionOutcome(True, "ok", None, "2026-12-17T01:10:00Z", m2),
                recorded_now=parse_iso_utc("2026-12-17T01:10:00Z"),
            )
            five_h_entry = [r for r in res if r.snapshot.source == "agy_gemini" and r.snapshot.window == "5h"][0]
            self.assertEqual(five_h_entry.transition.same_window_delta_pct, -3.0)

    def test_corrupted_sqlite_row_quarantined_as_malformed(self) -> None:
        with InProjectTempDir() as tmpdir:
            db_path = tmpdir / "tampered.sqlite3"
            storage = QuotaStorage(db_path)
            v = validate_manual_snapshot_input(
                "openclaw_google",
                [("monthly", "99%", None)],
                observed_at_raw="2026-12-17T01:00:00Z",
                now_dt=parse_iso_utc("2026-12-17T01:05:00Z"),
            )
            storage.record_manual_snapshots(v)

            # Simulate tampered row containing an injected secret note
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                "UPDATE quota_snapshots SET note = 'sk-TAMPERED_SECRET_99999' WHERE source = 'openclaw_google'"
            )
            conn.commit()
            conn.close()

            latest = storage.get_latest_by_source_window()
            snap, _ = latest[("openclaw_google", "monthly")]
            self.assertEqual(snap.record_state, "malformed")
            self.assertEqual(snap.error_code, "db_row_corrupted")
            self.assertIsNone(snap.note)
            self.assertIsNone(snap.remaining_pct)

            evals = {
                s.source: s
                for s in evaluate_all_sources(latest, parse_iso_utc("2026-12-17T01:05:00Z"))
            }
            self.assertEqual(evals["openclaw_google"].status, "malformed")
            self.assertFalse(evals["openclaw_google"].eligible)

    def test_v01_schema_migration_and_readonly_preservation(self) -> None:
        with InProjectTempDir() as tmpdir:
            db_path = tmpdir / "v01_legacy.sqlite3"
            obs_str = "2026-12-17T01:00:00Z"
            obs_ms = to_epoch_ms(parse_iso_utc(obs_str))
            conn = sqlite3.connect(str(db_path))
            conn.executescript(
                """
                CREATE TABLE quota_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    recorded_at_ms INTEGER NOT NULL,
                    observed_at TEXT NOT NULL,
                    observed_at_ms INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    shared_pool_id TEXT NOT NULL,
                    origin TEXT NOT NULL CHECK (origin IN ('live_agy', 'manual')),
                    window TEXT NOT NULL CHECK (window IN ('5h', 'daily', 'weekly', 'monthly')),
                    record_state TEXT NOT NULL CHECK (record_state IN ('ok', 'malformed', 'error')),
                    remaining_pct REAL CHECK (remaining_pct IS NULL OR (remaining_pct >= 0.0 AND remaining_pct <= 100.0)),
                    reset_at TEXT,
                    error_code TEXT,
                    note TEXT
                );
                """
            )
            conn.execute(
                """
                INSERT INTO quota_snapshots (
                    batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
                    source, shared_pool_id, origin, window, record_state,
                    remaining_pct, reset_at, error_code, note
                ) VALUES ('b_v01', ?, ?, ?, ?, 'agy_gemini', 'pool_agy_gemini', 'live_agy', '5h', 'ok', 99.0, '2026-12-17T05:00:00Z', NULL, NULL)
                """,
                (obs_str, obs_ms, obs_str, obs_ms),
            )
            conn.commit()
            conn.close()

            before_sha = hashlib.sha256(db_path.read_bytes()).hexdigest()
            os.chmod(db_path, 0o400)

            ro_storage = QuotaStorage(db_path, read_only=True)
            ro_latest = ro_storage.get_latest_by_source_window()
            self.assertEqual(ro_latest[("agy_gemini", "5h")][0].remaining_pct, 99.0)
            self.assertEqual(hashlib.sha256(db_path.read_bytes()).hexdigest(), before_sha)

            with self.assertRaises(SecurityViolationError):
                ro_storage.record_openclaw_outcome(
                    OpenClawCollectionOutcome(False, False, "error", "openclaw_timeout", obs_str, None, [])
                )

            os.chmod(db_path, 0o600)
            rw_storage = QuotaStorage(db_path)
            oc_outcome = OpenClawCollectionOutcome(
                ok=True,
                partial=False,
                record_state="ok",
                error_code=None,
                evaluated_at="2026-12-17T01:10:00Z",
                usage_updated_at="2026-12-17T01:09:30Z",
                providers=[
                    OpenClawProviderOutcome(
                        provider="google",
                        source="openclaw_google",
                        shared_pool_id="pool_openclaw_google",
                        ok=True,
                        record_state="ok",
                        error_code=None,
                        observed_at="2026-12-17T01:09:30Z",
                        metrics=[
                            ParsedQuotaMetric("openclaw_google", "pool_openclaw_google", "monthly", 91.1, "2027-01-01T00:00:00Z")
                        ],
                    ),
                    OpenClawProviderOutcome(
                        provider="openai",
                        source="openclaw_openai",
                        shared_pool_id="pool_codex_chatgpt",
                        ok=True,
                        record_state="ok",
                        error_code=None,
                        observed_at="2026-12-17T01:09:30Z",
                        metrics=[
                            ParsedQuotaMetric("openclaw_openai", "pool_codex_chatgpt", "5h", 78.0, "2026-12-17T05:00:00Z"),
                            ParsedQuotaMetric("openclaw_openai", "pool_codex_chatgpt", "weekly", 96.0, "2026-12-24T00:00:00Z"),
                        ],
                    ),
                ],
            )
            rw_storage.record_openclaw_outcome(oc_outcome, recorded_now=parse_iso_utc("2026-12-17T01:10:00Z"))
            history = rw_storage.get_history(limit=10)
            self.assertEqual(len(history), 4)
            v01_rows = [h for h in history if h.source == "agy_gemini"]
            self.assertEqual(v01_rows[0].id, 1)
            self.assertEqual(v01_rows[0].remaining_pct, 99.0)

    def test_openclaw_fail_closed_prevents_fallback_to_prior_optimistic_data(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "oc_fail_closed.sqlite3")
            t1 = parse_iso_utc("2026-12-17T01:00:00Z")
            ok_outcome = OpenClawCollectionOutcome(
                ok=True,
                partial=False,
                record_state="ok",
                error_code=None,
                evaluated_at="2026-12-17T01:00:00Z",
                usage_updated_at="2026-12-17T00:59:50Z",
                providers=[
                    OpenClawProviderOutcome(
                        provider="google",
                        source="openclaw_google",
                        shared_pool_id="pool_openclaw_google",
                        ok=True,
                        record_state="ok",
                        error_code=None,
                        observed_at="2026-12-17T00:59:50Z",
                        metrics=[
                            ParsedQuotaMetric("openclaw_google", "pool_openclaw_google", "monthly", 91.1, "2027-01-01T00:00:00Z")
                        ],
                    ),
                    OpenClawProviderOutcome(
                        provider="openai",
                        source="openclaw_openai",
                        shared_pool_id="pool_codex_chatgpt",
                        ok=True,
                        record_state="ok",
                        error_code=None,
                        observed_at="2026-12-17T00:59:50Z",
                        metrics=[
                            ParsedQuotaMetric("openclaw_openai", "pool_codex_chatgpt", "5h", 80.0, "2026-12-17T05:00:00Z"),
                            ParsedQuotaMetric("openclaw_openai", "pool_codex_chatgpt", "weekly", 95.0, "2026-12-24T00:00:00Z"),
                        ],
                    ),
                ],
            )
            storage.record_openclaw_outcome(ok_outcome, recorded_now=t1)

            # Isolated failure: google succeeds (85%, delta -6.1), openai fails -> must NOT fall back to 80%/95%
            t2 = parse_iso_utc("2026-12-17T01:10:00Z")
            partial_outcome = OpenClawCollectionOutcome(
                ok=False,
                partial=True,
                record_state="partial",
                error_code="openclaw_provider_error",
                evaluated_at="2026-12-17T01:10:00Z",
                usage_updated_at="2026-12-17T01:09:50Z",
                providers=[
                    OpenClawProviderOutcome(
                        provider="google",
                        source="openclaw_google",
                        shared_pool_id="pool_openclaw_google",
                        ok=True,
                        record_state="ok",
                        error_code=None,
                        observed_at="2026-12-17T01:09:50Z",
                        metrics=[
                            ParsedQuotaMetric("openclaw_google", "pool_openclaw_google", "monthly", 85.0, "2027-01-01T00:00:00Z")
                        ],
                    ),
                    OpenClawProviderOutcome(
                        provider="openai",
                        source="openclaw_openai",
                        shared_pool_id="pool_codex_chatgpt",
                        ok=False,
                        record_state="error",
                        error_code="openclaw_provider_error",
                        observed_at="2026-12-17T01:10:00Z",
                        metrics=[],
                    ),
                ],
            )
            res2 = storage.record_openclaw_outcome(partial_outcome, recorded_now=t2)
            g_res = [r for r in res2 if r.snapshot.source == "openclaw_google"][0]
            self.assertEqual(g_res.transition.same_window_delta_pct, -6.1)

            evals2 = {
                s.source: s
                for s in evaluate_all_sources(storage.get_latest_by_source_window(), t2)
            }
            self.assertEqual(evals2["openclaw_google"].status, "healthy")
            self.assertEqual(evals2["openclaw_google"].effective_remaining_pct, 85.0)
            self.assertEqual(evals2["openclaw_openai"].status, "unknown")
            self.assertFalse(evals2["openclaw_openai"].eligible)
            self.assertIsNone(evals2["openclaw_openai"].effective_remaining_pct)

            # Global stale failure -> both openclaw sources marked stale (not optimistic)
            t3 = parse_iso_utc("2026-12-17T01:20:00Z")
            stale_outcome = OpenClawCollectionOutcome(
                ok=False,
                partial=False,
                record_state="error",
                error_code="openclaw_stale_updated_at",
                evaluated_at="2026-12-17T01:20:00Z",
                usage_updated_at="2026-12-17T00:20:00Z",
                providers=[
                    OpenClawProviderOutcome("google", "openclaw_google", "pool_openclaw_google", False, "error", "openclaw_stale_updated_at", "2026-12-17T01:20:00Z", []),
                    OpenClawProviderOutcome("openai", "openclaw_openai", "pool_codex_chatgpt", False, "error", "openclaw_stale_updated_at", "2026-12-17T01:20:00Z", []),
                ],
            )
            storage.record_openclaw_outcome(stale_outcome, recorded_now=t3)
            evals3 = {
                s.source: s
                for s in evaluate_all_sources(storage.get_latest_by_source_window(), t3)
            }
            self.assertEqual(evals3["openclaw_google"].status, "stale")
            self.assertFalse(evals3["openclaw_google"].eligible)
            self.assertEqual(evals3["openclaw_openai"].status, "stale")
            self.assertFalse(evals3["openclaw_openai"].eligible)


if __name__ == "__main__":
    unittest.main()
