"""Unit tests for the read-only `openclaw status --usage --json` collector."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from avs_quota.models import ValidationError
from avs_quota.openclaw_collector import collect_openclaw_usage, parse_openclaw_usage_json
from avs_quota.time_utils import parse_iso_utc, to_epoch_ms
from tests.helpers import InProjectTempDir, write_fake_openclaw_script


def _make_valid_payload(
    updated_at: object,
    google_used: float = 8.900000000000006,
    google_reset: object = 1798761600000,
    openai_5h_used: float = 22,
    openai_5h_reset: object = 1797483600000,
    openai_week_used: float = 4,
    openai_week_reset: object = 1798070400000,
) -> str:
    payload = {
        "gateway": {"url": "ws://127.0.0.1:18789", "token": "GatewaySecretCanary999999999999"},
        "usage": {
            "updatedAt": updated_at,
            "providers": [
                {
                    "provider": "google",
                    "displayName": "Canary Google Display Name",
                    "authProfileId": "google:user.canary@example.com",
                    "summary": "Monthly allowance left 91.1%",
                    "windows": [
                        {
                            "label": "Monthly allowance",
                            "usedPercent": google_used,
                            "resetAt": google_reset,
                        }
                    ],
                },
                {
                    "provider": "openai",
                    "displayName": "Canary OpenAI Display Name",
                    "accountEmail": "openai.canary@example.com",
                    "authProfileId": "openai-codex:default",
                    "plan": "pro",
                    "billing": "subscription",
                    "windows": [
                        {
                            "label": "5h",
                            "usedPercent": openai_5h_used,
                            "resetAt": openai_5h_reset,
                        },
                        {
                            "label": "Week",
                            "usedPercent": openai_week_used,
                            "resetAt": openai_week_reset,
                        },
                    ],
                },
                {
                    "provider": "anthropic",
                    "displayName": "Unrelated Provider",
                    "windows": [{"label": "5h", "usedPercent": 99}],
                },
            ],
        },
    }
    return json.dumps(payload)


class OpenClawParserTests(unittest.TestCase):
    def test_parse_valid_official_usage_json_and_strip_identifiers(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        updated_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:29:45.123000Z"))
        raw = _make_valid_payload(updated_at=updated_ms)

        outcome = parse_openclaw_usage_json(raw, now_dt=now_dt, max_age_sec=1800, exit_code=0)
        self.assertTrue(outcome.ok)
        self.assertFalse(outcome.partial)
        self.assertEqual(outcome.record_state, "ok")
        self.assertIsNone(outcome.error_code)
        self.assertEqual(outcome.usage_updated_at, "2026-12-17T01:29:45.123000Z")
        self.assertEqual(len(outcome.metrics), 3)

        by_key = {(m.source, m.window): m for m in outcome.metrics}
        self.assertEqual(by_key[("openclaw_google", "monthly")].remaining_pct, 91.1)
        self.assertEqual(by_key[("openclaw_google", "monthly")].shared_pool_id, "pool_openclaw_google")
        self.assertEqual(by_key[("openclaw_openai", "5h")].remaining_pct, 78.0)
        self.assertEqual(by_key[("openclaw_openai", "5h")].shared_pool_id, "pool_codex_chatgpt")
        self.assertEqual(by_key[("openclaw_openai", "weekly")].remaining_pct, 96.0)

        serialized = json.dumps(outcome.to_dict(), ensure_ascii=False)
        for canary in (
            "user.canary@example.com",
            "openai.canary@example.com",
            "Canary Google Display Name",
            "Canary OpenAI Display Name",
            "GatewaySecretCanary999999999999",
            "openai-codex:default",
            "anthropic",
        ):
            self.assertNotIn(canary, serialized)

    def test_boundary_percentages_iso_offsets_and_none_reset(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        updated_sec = int(parse_iso_utc("2026-12-17T01:25:00Z").timestamp())
        raw = _make_valid_payload(
            updated_at=updated_sec,
            google_used=0,
            google_reset=None,
            openai_5h_used=100,
            openai_5h_reset="2026-12-17T14:00:00+09:00",  # 05:00:00Z
            openai_week_used=12.3456,
            openai_week_reset="2026-12-24T00:00:00Z",
        )
        outcome = parse_openclaw_usage_json(raw, now_dt=now_dt)
        self.assertTrue(outcome.ok)
        by_key = {(m.source, m.window): m for m in outcome.metrics}
        self.assertEqual(by_key[("openclaw_google", "monthly")].remaining_pct, 100.0)
        self.assertIsNone(by_key[("openclaw_google", "monthly")].reset_at)
        self.assertEqual(by_key[("openclaw_openai", "5h")].remaining_pct, 0.0)
        self.assertEqual(by_key[("openclaw_openai", "5h")].reset_at, "2026-12-17T05:00:00Z")
        self.assertEqual(by_key[("openclaw_openai", "weekly")].remaining_pct, 87.6544)

    def test_reject_malformed_missing_future_and_stale_inputs(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        fresh_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:29:00Z"))
        stale_ms = to_epoch_ms(parse_iso_utc("2026-12-17T00:50:00Z"))  # 40m ago > 1800s
        future_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:31:05Z"))  # +65s > 60s
        past_reset_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:28:00Z"))

        global_bad_cases: list[tuple[str, str, str, str]] = [
            ("empty", "", "malformed", "openclaw_empty_output"),
            ("bad_json", "{not-json", "malformed", "openclaw_invalid_json"),
            ("root_list", "[]", "malformed", "openclaw_invalid_json"),
            ("missing_usage", "{}", "malformed", "openclaw_missing_usage"),
            ("bad_updated_at", json.dumps({"usage": {"updatedAt": "bad", "providers": []}}), "malformed", "openclaw_invalid_updated_at"),
            ("future_updated_at", _make_valid_payload(future_ms), "malformed", "openclaw_future_updated_at"),
            ("stale_updated_at", _make_valid_payload(stale_ms), "error", "openclaw_stale_updated_at"),
            ("bad_providers", json.dumps({"usage": {"updatedAt": fresh_ms, "providers": {}}}), "malformed", "openclaw_invalid_providers"),
            ("bad_provider_elem", json.dumps({"usage": {"updatedAt": fresh_ms, "providers": [123]}}), "malformed", "openclaw_invalid_provider_entry"),
        ]
        for label, raw, exp_state, exp_code in global_bad_cases:
            with self.subTest(label=label):
                out = parse_openclaw_usage_json(raw, now_dt=now_dt, max_age_sec=1800)
                self.assertFalse(out.ok)
                self.assertEqual(out.record_state, exp_state)
                self.assertEqual(out.error_code, exp_code)
                self.assertEqual(out.metrics, [])

        # Provider-level rejections on openai
        bad_openai_cases: list[tuple[str, dict, str, str]] = [
            ("missing_win", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": 10}]}, "malformed", "openclaw_missing_expected_window"),
            ("unknown_win", {"provider": "openai", "windows": [{"label": "Daily", "usedPercent": 10}]}, "malformed", "openclaw_unknown_window"),
            ("dup_win", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": 10}, {"label": "5h", "usedPercent": 20}]}, "malformed", "openclaw_duplicate_window"),
            ("bool_pct", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": True}, {"label": "Week", "usedPercent": 10}]}, "malformed", "openclaw_invalid_used_percent"),
            ("neg_pct", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": -0.5}, {"label": "Week", "usedPercent": 10}]}, "malformed", "openclaw_out_of_range_percent"),
            ("over_100", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": 100.1}, {"label": "Week", "usedPercent": 10}]}, "malformed", "openclaw_out_of_range_percent"),
            ("bad_reset", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": 10, "resetAt": "bad"}, {"label": "Week", "usedPercent": 10}]}, "malformed", "openclaw_invalid_reset_at"),
            ("passed_reset", {"provider": "openai", "windows": [{"label": "5h", "usedPercent": 10, "resetAt": past_reset_ms}, {"label": "Week", "usedPercent": 10}]}, "error", "openclaw_reset_window_passed"),
        ]
        for label, bad_openai, exp_state, exp_code in bad_openai_cases:
            with self.subTest(label=label):
                payload = json.dumps(
                    {
                        "usage": {
                            "updatedAt": fresh_ms,
                            "providers": [
                                {
                                    "provider": "google",
                                    "windows": [{"label": "Monthly allowance", "usedPercent": 10}],
                                },
                                bad_openai,
                            ],
                        }
                    }
                )
                out = parse_openclaw_usage_json(payload, now_dt=now_dt)
                self.assertFalse(out.ok)
                self.assertTrue(out.partial)
                by_prov = {p.provider: p for p in out.providers}
                self.assertTrue(by_prov["google"].ok)
                self.assertFalse(by_prov["openai"].ok)
                self.assertEqual(by_prov["openai"].record_state, exp_state)
                self.assertEqual(by_prov["openai"].error_code, exp_code)

    def test_provider_failure_isolation_and_error_privacy(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        fresh_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:29:00Z"))
        canary_err = "Bearer sk" + "-CANARY_PROVIDER_ERR_99999 user@example.com"
        payload = json.dumps(
            {
                "usage": {
                    "updatedAt": fresh_ms,
                    "providers": [
                        {
                            "provider": "google",
                            "error": canary_err,
                            "windows": [{"label": "Monthly allowance", "usedPercent": 5}],
                        },
                        {
                            "provider": "openai",
                            "windows": [
                                {"label": "5h", "usedPercent": 20},
                                {"label": "Week", "usedPercent": 10},
                            ],
                        },
                    ],
                }
            }
        )
        out = parse_openclaw_usage_json(payload, now_dt=now_dt)
        self.assertFalse(out.ok)
        self.assertTrue(out.partial)
        self.assertEqual(out.record_state, "partial")
        by_prov = {p.provider: p for p in out.providers}
        self.assertFalse(by_prov["google"].ok)
        self.assertEqual(by_prov["google"].error_code, "openclaw_provider_error")
        self.assertTrue(by_prov["openai"].ok)
        self.assertEqual(len(out.metrics), 2)
        self.assertNotIn("sk" + "-CANARY_PROVIDER_ERR_99999", json.dumps(out.to_dict()))
        self.assertNotIn("user@example.com", json.dumps(out.to_dict()))


class OpenClawSubprocessTests(unittest.TestCase):
    def test_subprocess_no_shell_default_timeout_60_and_path(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        fresh_ms = to_epoch_ms(parse_iso_utc("2026-12-17T01:29:30Z"))
        captured: dict[str, object] = {}

        def fake_runner(cmd, **kwargs):
            captured["cmd"] = cmd
            captured.update(kwargs)
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=0,
                stdout=_make_valid_payload(fresh_ms),
                stderr="",
            )

        with InProjectTempDir() as tmpdir:
            fake_bin = write_fake_openclaw_script(tmpdir, "#!/bin/sh\nexit 0\n")
            outcome = collect_openclaw_usage(
                openclaw_bin=str(fake_bin),
                now_dt=now_dt,
                runner=fake_runner,
            )

        self.assertTrue(outcome.ok)
        self.assertEqual(captured["cmd"], [str(fake_bin), "status", "--usage", "--json"])
        self.assertEqual(captured["shell"], False)
        self.assertEqual(captured["stdin"], subprocess.DEVNULL)
        self.assertEqual(captured["timeout"], 60.0)
        self.assertIn(str(Path(fake_bin).parent), captured["env"]["PATH"].split(":"))

    def test_timeouts_missing_oserror_nonzero_and_privacy(self) -> None:
        now_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        secret = "sk" + "-OPENCLAW_STDERR_SECRET_77777"

        def timeout_runner(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=60.0)

        def oserror_runner(cmd, **kwargs):
            raise OSError("exec failure")

        def fail_runner(cmd, **kwargs):
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=1,
                stdout=f"token={secret}",
                stderr=f"Authorization: Bearer {secret} leaked@example.com",
            )

        with self.assertRaises(ValidationError):
            collect_openclaw_usage(timeout_sec=61.0, now_dt=now_dt)
        with self.assertRaises(ValidationError):
            collect_openclaw_usage(timeout_sec=0.0, now_dt=now_dt)

        with InProjectTempDir() as tmpdir:
            fake_bin = write_fake_openclaw_script(tmpdir, "#!/bin/sh\nexit 0\n")
            out_to = collect_openclaw_usage(str(fake_bin), now_dt=now_dt, runner=timeout_runner)
            out_os = collect_openclaw_usage(str(fake_bin), now_dt=now_dt, runner=oserror_runner)
            out_nz = collect_openclaw_usage(str(fake_bin), now_dt=now_dt, runner=fail_runner)
            out_missing = collect_openclaw_usage(str(tmpdir / "missing_openclaw"), now_dt=now_dt)

        self.assertEqual(out_to.error_code, "openclaw_timeout")
        self.assertEqual(out_os.error_code, "openclaw_exec_oserror")
        self.assertEqual(out_nz.error_code, "openclaw_nonzero_exit")
        self.assertEqual(out_missing.error_code, "openclaw_not_found")
        for out in (out_to, out_os, out_nz, out_missing):
            self.assertFalse(out.ok)
            dumped = json.dumps(out.to_dict())
            self.assertNotIn(secret, dumped)
            self.assertNotIn("leaked@example.com", dumped)


if __name__ == "__main__":
    unittest.main()
