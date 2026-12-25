"""Unit tests for shared-pool deduplication and work-type recommendation rules."""

from __future__ import annotations

import unittest

from avs_quota.agy_collector import parse_agy_usage_tab_output
from avs_quota.manual_snapshot import validate_manual_snapshot_input
from avs_quota.models import WORK_TYPE_SPECS, AgyCollectionOutcome
from avs_quota.openclaw_collector import parse_openclaw_usage_json
from avs_quota.pools import evaluate_all_sources, evaluate_shared_pools
from avs_quota.recommender import recommend_all_work_types, recommend_for_work_type
from avs_quota.storage import QuotaStorage
from avs_quota.time_utils import parse_iso_utc, to_epoch_ms
from tests.helpers import InProjectTempDir


class PoolsAndRecommenderTests(unittest.TestCase):
    def test_unknown_stale_malformed_exhausted_never_recommended(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "ineligible.sqlite3")
            now_dt = parse_iso_utc("2026-12-17T03:00:00Z")

            # 1) agy_gemini: 5h=0% (exhausted) even though weekly=99%
            #    agy_claude_gpt: 5h & weekly valid, but observed 1h ago -> stale for live_max_age=1800s!
            metrics = parse_agy_usage_tab_output(
                "Gemini Models\tWeekly Limit Remaining\t99%\t2026-12-20T00:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t0%\t2026-12-17T06:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t100%\t\n"
            )
            storage.record_agy_outcome(
                AgyCollectionOutcome(True, "ok", None, "2026-12-17T02:00:00Z", metrics),
                recorded_now=now_dt,
            )

            # 2) openclaw_google: observed freshly, BUT reset_at already passed (02:55 < 03:00) -> stale!
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "openclaw_google",
                    [("monthly", "95%", "2026-12-17T02:55:00Z")],
                    observed_at_raw="2026-12-17T02:50:00Z",
                    now_dt=parse_iso_utc("2026-12-17T02:51:00Z"),
                ),
                recorded_now=now_dt,
            )

            # 3) codex_chatgpt: never recorded -> unknown!
            # 4) gemini_app: malformed future timestamp (03:05 > 03:00 + 60s)
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "gemini_app",
                    [("daily", "90%", None)],
                    observed_at_raw="2026-12-17T03:05:00Z",
                    now_dt=parse_iso_utc("2026-12-17T03:05:00Z"),
                ),
                recorded_now=now_dt,
            )

            latest = storage.get_latest_by_source_window()
            src_evals = evaluate_all_sources(latest, now_dt=now_dt)
            by_src = {s.source: s for s in src_evals}
            self.assertEqual(by_src["openclaw_google"].status, "stale")
            self.assertEqual(by_src["codex_chatgpt"].status, "unknown")
            self.assertEqual(by_src["gemini_app"].status, "malformed")

            pools = evaluate_shared_pools(src_evals)
            recs = recommend_all_work_types(pools)
            for wt in WORK_TYPE_SPECS:
                rec = recs[wt]
                self.assertFalse(rec.dispatch_performed)
                self.assertIsNone(rec.primary)
                self.assertIsNone(rec.fallback)
                self.assertEqual(rec.candidates, [])

        # Separate check: fresh agy_gemini with 0% in 5h and 99% in weekly MUST be exhausted & excluded
        with InProjectTempDir() as tmpdir2:
            storage2 = QuotaStorage(tmpdir2 / "exhausted.sqlite3")
            now2 = parse_iso_utc("2026-12-17T03:00:00Z")
            metrics2 = parse_agy_usage_tab_output(
                "Gemini Models\tWeekly Limit Remaining\t99%\t2026-12-20T00:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t0%\t2026-12-17T06:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t80%\t\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t80%\t\n"
            )
            storage2.record_agy_outcome(
                AgyCollectionOutcome(True, "ok", None, "2026-12-17T02:55:00Z", metrics2),
                recorded_now=now2,
            )
            src_evals2 = evaluate_all_sources(storage2.get_latest_by_source_window(), now_dt=now2)
            pools2 = evaluate_shared_pools(src_evals2)
            by_pool2 = {p.pool_id: p for p in pools2}
            self.assertEqual(by_pool2["pool_agy_gemini"].status, "exhausted")
            self.assertFalse(by_pool2["pool_agy_gemini"].eligible)

            rec_coding = recommend_for_work_type("coding", pools2)
            self.assertEqual(rec_coding.primary.shared_pool_id, "pool_agy_claude_gpt")
            self.assertIsNone(rec_coding.fallback)
            excluded_ids = {e.shared_pool_id for e in rec_coding.excluded_pools}
            self.assertIn("pool_agy_gemini", excluded_ids)

    def test_conservative_shared_pool_deduplication(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "dedup.sqlite3")
            now_dt = parse_iso_utc("2026-12-17T02:00:00Z")

            # codex (80%) and chatgpt (45%) map to pool_codex_chatgpt
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "codex",
                    [("5h", "80%", "2026-12-17T05:00:00Z")],
                    observed_at_raw="2026-12-17T01:55:00Z",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "chatgpt",
                    [("5h", "45%", "2026-12-17T05:00:00Z")],
                    observed_at_raw="2026-12-17T01:56:00Z",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )

            src_evals = evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=now_dt)
            pools = evaluate_shared_pools(src_evals)
            openai_pools = [p for p in pools if p.pool_id == "pool_codex_chatgpt"]
            self.assertEqual(len(openai_pools), 1)
            pool = openai_pools[0]
            self.assertTrue(pool.dedup_applied)
            self.assertEqual(pool.effective_remaining_pct, 45.0)
            self.assertEqual(pool.bottleneck_source, "chatgpt")
            self.assertEqual(set(pool.recorded_sources), {"codex", "chatgpt"})

            rec = recommend_for_work_type("verification", pools)
            self.assertEqual(rec.primary.shared_pool_id, "pool_codex_chatgpt")
            self.assertIsNone(rec.fallback)

            # Now make chatgpt stale while codex stays fresh -> whole pool MUST become stale!
            later_dt = parse_iso_utc("2026-12-17T05:05:00Z")
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "codex",
                    [("5h", "85%", "2026-12-17T09:00:00Z")],
                    observed_at_raw="2026-12-17T05:04:00Z",
                    now_dt=later_dt,
                ),
                recorded_now=later_dt,
            )
            src_later = evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=later_dt)
            pools_later = {p.pool_id: p for p in evaluate_shared_pools(src_later)}
            self.assertEqual(pools_later["pool_codex_chatgpt"].status, "stale")
            self.assertFalse(pools_later["pool_codex_chatgpt"].eligible)

    def test_custom_shared_pool_merges_and_dedups(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "custom_pool.sqlite3")
            now_dt = parse_iso_utc("2026-12-17T02:00:00Z")
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "openclaw_google",
                    [("monthly", "90%", None)],
                    observed_at_raw="2026-12-17T01:50:00Z",
                    shared_pool_raw="pool_shared_google",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "gemini_app",
                    [("daily", "25%", None)],
                    observed_at_raw="2026-12-17T01:55:00Z",
                    shared_pool_raw="pool_shared_google",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )
            pools = evaluate_shared_pools(
                evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=now_dt)
            )
            merged = [p for p in pools if p.pool_id == "pool_shared_google"]
            self.assertEqual(len(merged), 1)
            self.assertTrue(merged[0].dedup_applied)
            self.assertEqual(merged[0].effective_remaining_pct, 25.0)
            self.assertEqual(merged[0].bottleneck_source, "gemini_app")

    def test_missing_required_window_and_single_low_pool_fallback(self) -> None:
        with InProjectTempDir() as tmpdir:
            import sqlite3
            from avs_quota.time_utils import to_epoch_ms

            db_path = tmpdir / "partial_agy.sqlite3"
            storage = QuotaStorage(db_path)
            now_dt = parse_iso_utc("2026-12-17T02:00:00Z")
            obs_str = "2026-12-17T01:55:00Z"
            obs_ms = to_epoch_ms(parse_iso_utc(obs_str))
            # Insert only 1 agy_gemini window (missing weekly) + 1 low-quota gemini_app (10%)
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                """
                INSERT INTO quota_snapshots (
                    batch_id, recorded_at, recorded_at_ms, observed_at, observed_at_ms,
                    source, shared_pool_id, origin, window, record_state,
                    remaining_pct, reset_at, error_code, note
                ) VALUES (?, ?, ?, ?, ?, 'agy_gemini', 'pool_agy_gemini', 'live_agy', '5h', 'ok', 95.0, NULL, NULL, NULL)
                """,
                ("b1", obs_str, obs_ms, obs_str, obs_ms),
            )
            conn.commit()
            conn.close()

            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "gemini_app",
                    [("daily", "10%", None)],
                    observed_at_raw="2026-12-17T01:55:00Z",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )

            src_evals = evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=now_dt)
            by_src = {s.source: s for s in src_evals}
            self.assertEqual(by_src["agy_gemini"].status, "malformed")
            self.assertEqual(by_src["agy_gemini"].reason_code, "missing_required_window")
            self.assertFalse(by_src["agy_gemini"].eligible)

            pools = evaluate_shared_pools(src_evals)
            rec = recommend_for_work_type("research", pools)
            self.assertEqual(rec.primary.shared_pool_id, "pool_gemini_app")
            self.assertEqual(rec.primary.status, "low")
            self.assertIn("잔여량 주의", rec.rationale_ko)
            self.assertIsNone(rec.fallback)

    def test_work_type_routing_and_low_quota_caution(self) -> None:
        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "routing.sqlite3")
            now_dt = parse_iso_utc("2026-12-17T02:00:00Z")

            metrics = parse_agy_usage_tab_output(
                "Gemini Models\tWeekly Limit Remaining\t90%\t2026-12-20T00:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t90%\t2026-12-17T05:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t90%\t\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t90%\t\n"
            )
            storage.record_agy_outcome(
                AgyCollectionOutcome(True, "ok", None, "2026-12-17T01:55:00Z", metrics),
                recorded_now=now_dt,
            )
            for src, win, pct in (
                ("openclaw_google", "monthly", "90%"),
                ("codex_chatgpt", "5h", "90%"),
                ("gemini_app", "daily", "10%"),  # low status (<15%)
            ):
                storage.record_manual_snapshots(
                    validate_manual_snapshot_input(
                        src,
                        [(win, pct, None)],
                        observed_at_raw="2026-12-17T01:55:00Z",
                        now_dt=now_dt,
                    ),
                    recorded_now=now_dt,
                )

            pools = evaluate_shared_pools(
                evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=now_dt)
            )
            recs = recommend_all_work_types(pools)

            self.assertEqual(recs["coding"].primary.shared_pool_id, "pool_agy_gemini")
            self.assertEqual(recs["verification"].primary.shared_pool_id, "pool_codex_chatgpt")
            self.assertEqual(recs["orchestration"].primary.shared_pool_id, "pool_openclaw_google")
            self.assertEqual(recs["research"].primary.shared_pool_id, "pool_openclaw_google")
            self.assertEqual(recs["lightweight"].primary.shared_pool_id, "pool_openclaw_google")

            # Low-quota pool_gemini_app is ranked at the bottom behind healthy pools
            self.assertEqual(recs["research"].candidates[-1].shared_pool_id, "pool_gemini_app")
            self.assertEqual(recs["research"].candidates[-1].status, "low")
            for rec in recs.values():
                self.assertFalse(rec.dispatch_performed)
                self.assertNotEqual(rec.primary.shared_pool_id, rec.fallback.shared_pool_id)

    def test_openclaw_shared_pool_dedup_and_bad_evidence_exclusion(self) -> None:
        import json

        with InProjectTempDir() as tmpdir:
            storage = QuotaStorage(tmpdir / "oc_pool.sqlite3")
            now_dt = parse_iso_utc("2026-12-17T02:00:00Z")
            upd_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:59:00Z"))
            payload = json.dumps(
                {
                    "usage": {
                        "updatedAt": upd_ms,
                        "providers": [
                            {
                                "provider": "google",
                                "windows": [
                                    {
                                        "label": "Monthly allowance",
                                        "usedPercent": 8.9,
                                        "resetAt": to_epoch_ms(parse_iso_utc("2027-01-01T00:00:00Z")),
                                    }
                                ],
                            },
                            {
                                "provider": "openai",
                                "windows": [
                                    {
                                        "label": "5h",
                                        "usedPercent": 22,
                                        "resetAt": to_epoch_ms(parse_iso_utc("2026-12-17T06:00:00Z")),
                                    },
                                    {
                                        "label": "Week",
                                        "usedPercent": 4,
                                        "resetAt": to_epoch_ms(parse_iso_utc("2026-12-24T00:00:00Z")),
                                    },
                                ],
                            },
                        ],
                    }
                }
            )
            oc_out = parse_openclaw_usage_json(payload, now_dt=now_dt)
            storage.record_openclaw_outcome(oc_out, recorded_now=now_dt)

            # Manual codex lower remaining (50%) must conservatively govern pool_codex_chatgpt
            storage.record_manual_snapshots(
                validate_manual_snapshot_input(
                    "codex",
                    [("5h", "50%", "2026-12-17T06:00:00Z")],
                    observed_at_raw="2026-12-17T01:58:00Z",
                    now_dt=now_dt,
                ),
                recorded_now=now_dt,
            )

            pools = evaluate_shared_pools(
                evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=now_dt)
            )
            by_pool = {p.pool_id: p for p in pools}
            self.assertTrue(by_pool["pool_codex_chatgpt"].dedup_applied)
            self.assertEqual(by_pool["pool_codex_chatgpt"].effective_remaining_pct, 50.0)
            self.assertEqual(by_pool["pool_codex_chatgpt"].bottleneck_source, "codex")
            self.assertEqual(by_pool["pool_openclaw_google"].effective_remaining_pct, 91.1)

            rec = recommend_for_work_type("research", pools)
            self.assertEqual(rec.primary.shared_pool_id, "pool_openclaw_google")
            self.assertEqual(rec.fallback.shared_pool_id, "pool_codex_chatgpt")

            # After 5h reset passes (06:00:01Z) and openclaw_google exceeds live_max_age_sec (1800s), NO eligible picks
            later_dt = parse_iso_utc("2026-12-17T06:00:01Z")
            pools_later = evaluate_shared_pools(
                evaluate_all_sources(storage.get_latest_by_source_window(), now_dt=later_dt)
            )
            recs_later = recommend_all_work_types(pools_later)
            for wt_rec in recs_later.values():
                self.assertIsNone(wt_rec.primary)
                self.assertIsNone(wt_rec.fallback)
                self.assertEqual(wt_rec.candidates, [])


if __name__ == "__main__":
    unittest.main()
