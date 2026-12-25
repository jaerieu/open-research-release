"""Unit tests for the read-only `agy usage` collector and tab parser."""

from __future__ import annotations

import json
import subprocess
import unittest

from avs_quota.agy_collector import collect_agy_usage, parse_agy_usage_tab_output
from avs_quota.models import AgyParseError
from avs_quota.time_utils import parse_iso_utc
from tests.helpers import InProjectTempDir, write_fake_agy_script


class AgyParserTests(unittest.TestCase):
    def test_parse_exact_live_format(self) -> None:
        sample = (
            "Gemini Models\tWeekly Limit Remaining\t98%\t2026-12-19T21:46:14Z\n"
            "Gemini Models\tFive Hour Limit Remaining\t99%\t2026-12-16T19:44:40Z\n"
            "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n"
            "Claude and GPT models\tFive Hour Limit Remaining\t100%\t\n"
        )
        metrics = parse_agy_usage_tab_output(sample)
        self.assertEqual(len(metrics), 4)
        by_key = {(m.source, m.window): m for m in metrics}
        self.assertEqual(by_key[("agy_gemini", "weekly")].remaining_pct, 98.0)
        self.assertEqual(by_key[("agy_gemini", "weekly")].reset_at, "2026-12-19T21:46:14Z")
        self.assertEqual(by_key[("agy_gemini", "5h")].remaining_pct, 99.0)
        self.assertEqual(by_key[("agy_gemini", "5h")].reset_at, "2026-12-16T19:44:40Z")
        self.assertEqual(by_key[("agy_claude_gpt", "weekly")].remaining_pct, 100.0)
        self.assertIsNone(by_key[("agy_claude_gpt", "weekly")].reset_at)
        self.assertEqual(by_key[("agy_claude_gpt", "5h")].remaining_pct, 100.0)
        self.assertIsNone(by_key[("agy_claude_gpt", "5h")].reset_at)

    def test_parse_crlf_three_columns_decimals_and_plus00(self) -> None:
        sample = (
            "Gemini Models\tWeekly Limit Remaining\t0%\t2026-12-19T21:46:14+00:00\r\n"
            "Gemini Models\tFive Hour Limit Remaining\t98.75%\t2026-12-16T19:44:40Z\r\n"
            "Claude and GPT models\tWeekly Limit Remaining\t100%\r\n"
            "Claude and GPT models\tFive Hour Limit Remaining\t55.5%\t\r\n"
        )
        metrics = parse_agy_usage_tab_output(sample)
        by_key = {(m.source, m.window): m for m in metrics}
        self.assertEqual(by_key[("agy_gemini", "weekly")].remaining_pct, 0.0)
        self.assertEqual(by_key[("agy_gemini", "weekly")].reset_at, "2026-12-19T21:46:14Z")
        self.assertEqual(by_key[("agy_gemini", "5h")].remaining_pct, 98.75)
        self.assertEqual(by_key[("agy_claude_gpt", "5h")].remaining_pct, 55.5)

    def test_reject_malformed_outputs(self) -> None:
        base_rows = [
            "Gemini Models\tWeekly Limit Remaining\t98%\t2026-12-19T21:46:14Z",
            "Gemini Models\tFive Hour Limit Remaining\t99%\t2026-12-16T19:44:40Z",
            "Claude and GPT models\tWeekly Limit Remaining\t100%\t",
            "Claude and GPT models\tFive Hour Limit Remaining\t100%\t",
        ]
        bad_cases = {
            "empty": "",
            "whitespace": "   \n\t\n",
            "missing_row": "\n".join(base_rows[:3]),
            "duplicate_row": "\n".join(base_rows + [base_rows[0]]),
            "unknown_group": "\n".join(["Other Models\tWeekly Limit Remaining\t98%\t"] + base_rows[1:]),
            "unknown_window": "\n".join(["Gemini Models\tMonthly Limit Remaining\t98%\t"] + base_rows[1:]),
            "spaces_not_tabs": "\n".join(["Gemini Models  Weekly Limit Remaining  98%"] + base_rows[1:]),
            "too_many_cols": "\n".join([base_rows[0] + "\textra"] + base_rows[1:]),
            "negative_pct": "\n".join(["Gemini Models\tWeekly Limit Remaining\t-1%\t"] + base_rows[1:]),
            "over_100_pct": "\n".join(["Gemini Models\tWeekly Limit Remaining\t101%\t"] + base_rows[1:]),
            "missing_percent_sign": "\n".join(["Gemini Models\tWeekly Limit Remaining\t98\t"] + base_rows[1:]),
            "naive_reset": "\n".join(["Gemini Models\tWeekly Limit Remaining\t98%\t2026-12-19T21:46:14"] + base_rows[1:]),
            "non_utc_reset": "\n".join(["Gemini Models\tWeekly Limit Remaining\t98%\t2026-12-19T21:46:14+10:00"] + base_rows[1:]),
        }
        for label, payload in bad_cases.items():
            with self.subTest(label=label):
                with self.assertRaises(AgyParseError):
                    parse_agy_usage_tab_output(payload)


class AgyCollectorSubprocessTests(unittest.TestCase):
    def test_runner_invoked_without_shell_and_respects_timeout(self) -> None:
        observed_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        captured_kwargs: dict[str, object] = {}

        def fake_runner(cmd, **kwargs):
            captured_kwargs["cmd"] = cmd
            captured_kwargs.update(kwargs)
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=0,
                stdout=(
                    "Gemini Models\tWeekly Limit Remaining\t98%\t2026-12-19T21:46:14Z\n"
                    "Gemini Models\tFive Hour Limit Remaining\t99%\t2026-12-17T04:00:00Z\n"
                    "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n"
                    "Claude and GPT models\tFive Hour Limit Remaining\t100%\t\n"
                ),
                stderr="",
            )

        with InProjectTempDir() as tmpdir:
            fake_bin = write_fake_agy_script(tmpdir, "#!/bin/sh\nexit 0\n")
            outcome = collect_agy_usage(
                agy_bin=str(fake_bin),
                timeout_sec=7.5,
                now_dt=observed_dt,
                runner=fake_runner,
            )

        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.record_state, "ok")
        self.assertEqual(captured_kwargs["shell"], False)
        self.assertEqual(captured_kwargs["timeout"], 7.5)
        self.assertEqual(captured_kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(captured_kwargs["cmd"], [str(fake_bin), "usage"])

    def test_timeout_and_oserror_fail_closed(self) -> None:
        observed_dt = parse_iso_utc("2026-12-17T01:30:00Z")

        def timeout_runner(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=5.0)

        def os_err_runner(cmd, **kwargs):
            raise OSError("exec error")

        with InProjectTempDir() as tmpdir:
            fake_bin = write_fake_agy_script(tmpdir, "#!/bin/sh\nexit 0\n")
            res_timeout = collect_agy_usage(str(fake_bin), 5.0, observed_dt, runner=timeout_runner)
            res_os = collect_agy_usage(str(fake_bin), 5.0, observed_dt, runner=os_err_runner)
            res_missing = collect_agy_usage(str(tmpdir / "does_not_exist"), 5.0, observed_dt)

        self.assertFalse(res_timeout.ok)
        self.assertEqual(res_timeout.record_state, "error")
        self.assertEqual(res_timeout.error_code, "agy_timeout")

        self.assertFalse(res_os.ok)
        self.assertEqual(res_os.record_state, "error")
        self.assertEqual(res_os.error_code, "agy_exec_oserror")

        self.assertFalse(res_missing.ok)
        self.assertEqual(res_missing.error_code, "agy_not_found")

    def test_nonzero_exit_and_malformed_never_retain_raw_secrets(self) -> None:
        observed_dt = parse_iso_utc("2026-12-17T01:30:00Z")
        secret = "sk" + "-FAKE_SECRET_DO_NOT_LEAK_99999"

        def fail_runner(cmd, **kwargs):
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=1,
                stdout=f"oauth_token={secret}",
                stderr=f"Authorization: Bearer {secret} user@example.com",
            )

        def bad_stdout_runner(cmd, **kwargs):
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=0,
                stdout=f"UnknownGroup\tWeekly\t{secret}\n",
                stderr=f"Bearer {secret}",
            )

        with InProjectTempDir() as tmpdir:
            fake_bin = write_fake_agy_script(tmpdir, "#!/bin/sh\nexit 1\n")
            res_fail = collect_agy_usage(str(fake_bin), 5.0, observed_dt, runner=fail_runner)
            res_bad = collect_agy_usage(str(fake_bin), 5.0, observed_dt, runner=bad_stdout_runner)

        self.assertFalse(res_fail.ok)
        self.assertEqual(res_fail.record_state, "error")
        self.assertEqual(res_fail.error_code, "agy_nonzero_exit")
        self.assertNotIn(secret, json.dumps(res_fail.to_dict()))
        self.assertNotIn("user@example.com", json.dumps(res_fail.to_dict()))

        self.assertFalse(res_bad.ok)
        self.assertEqual(res_bad.record_state, "malformed")
        self.assertNotIn(secret, json.dumps(res_bad.to_dict()))


if __name__ == "__main__":
    unittest.main()
