"""Unit tests for ISO UTC time handling, path confinement, permissions, and secret filters."""

from __future__ import annotations

import os
import stat
import unittest
from datetime import datetime, timedelta, timezone

from avs_quota.models import SecurityViolationError, ValidationError
from avs_quota.security import (
    PROJECT_ROOT,
    ensure_private_directory,
    harden_private_file,
    resolve_confined_path,
    validate_pool_id,
    validate_safe_note,
)
from avs_quota.time_utils import format_iso_utc, normalize_timestamp_utc, parse_iso_utc, to_epoch_ms
from tests.helpers import InProjectTempDir


class TimeUtilsTests(unittest.TestCase):
    def test_parse_valid_iso_utc(self) -> None:
        dt_z = parse_iso_utc("2026-12-17T01:30:00Z")
        self.assertEqual(dt_z, datetime(2026, 12, 17, 1, 30, 0, tzinfo=timezone.utc))

        dt_offset = parse_iso_utc("2026-12-17T01:30:00+00:00")
        self.assertEqual(dt_offset, dt_z)

        dt_frac = parse_iso_utc("2026-12-17T01:30:00.123456Z")
        self.assertEqual(dt_frac.microsecond, 123456)
        self.assertEqual(format_iso_utc(dt_frac), "2026-12-17T01:30:00.123456Z")

    def test_reject_non_utc_and_malformed_timestamps(self) -> None:
        bad_values = [
            "2026-12-17T01:30:00",
            "2026-12-17 01:30:00Z",
            "2026-12-17T01:30:00+10:00",
            "2026-12-17T01:30:00-00:00",
            "2026-02-30T00:00:00Z",
            "not-a-date",
            "",
        ]
        for raw in bad_values:
            with self.subTest(raw=raw):
                with self.assertRaises(ValidationError):
                    parse_iso_utc(raw)

    def test_format_converts_aware_datetime_and_epoch_ms_orders_fractional(self) -> None:
        brisbane = timezone(timedelta(hours=10))
        local_dt = datetime(2026, 12, 17, 11, 30, 0, tzinfo=brisbane)
        self.assertEqual(format_iso_utc(local_dt), "2026-12-17T01:30:00Z")

        t1 = parse_iso_utc("2026-12-17T01:30:00.500000Z")
        t2 = parse_iso_utc("2026-12-17T01:30:01Z")
        self.assertLess(to_epoch_ms(t1), to_epoch_ms(t2))

        with self.assertRaises(ValidationError):
            format_iso_utc(datetime(2026, 12, 17, 1, 30, 0))

    def test_normalize_timestamp_utc_supports_epoch_ms_sec_and_iso_offsets(self) -> None:
        # Exact millisecond precision preserved
        ms_exact = 1797466727123
        dt_ms = normalize_timestamp_utc(ms_exact)
        self.assertEqual(to_epoch_ms(dt_ms), ms_exact)

        # Float epoch ms and integer epoch seconds
        dt_sec = normalize_timestamp_utc(1797466727)
        self.assertEqual(to_epoch_ms(dt_sec), 1797466727000)
        dt_ms_float = normalize_timestamp_utc(1797466727123.0)
        self.assertEqual(to_epoch_ms(dt_ms_float), ms_exact)

        # ISO-8601 with non-UTC offset normalized to UTC
        dt_tz = normalize_timestamp_utc("2026-12-17T11:30:00+10:00")
        self.assertEqual(format_iso_utc(dt_tz), "2026-12-17T01:30:00Z")

        for bad in (None, True, False, 0, -5, 12345, 999999999999999, float("nan"), "", "2026-12-17", "2026-12-17T01:30:00", "2026-12-17T01:30:00-00:00"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    normalize_timestamp_utc(bad)


class SecurityAndConfinementTests(unittest.TestCase):
    def test_path_confinement(self) -> None:
        inside = resolve_confined_path("data/quota_history.sqlite3")
        self.assertEqual(inside, PROJECT_ROOT / "data" / "quota_history.sqlite3")

        with self.assertRaises(SecurityViolationError):
            resolve_confined_path("/tmp/outside_quota.sqlite3")

        with self.assertRaises(SecurityViolationError):
            resolve_confined_path("../outside_quota.sqlite3")

        with self.assertRaises(SecurityViolationError):
            resolve_confined_path(str(PROJECT_ROOT))

        with self.assertRaises(SecurityViolationError):
            resolve_confined_path("")

    def test_symlink_escape_rejected(self) -> None:
        with InProjectTempDir() as tmpdir:
            escape_link = tmpdir / "escape_parent"
            os.symlink(PROJECT_ROOT.parent, escape_link)
            with self.assertRaises(SecurityViolationError):
                resolve_confined_path(escape_link / "outside.sqlite3")

    def test_private_directory_and_file_permissions(self) -> None:
        with InProjectTempDir() as tmpdir:
            priv_dir = tmpdir / "private_data"
            ensure_private_directory(priv_dir)
            self.assertEqual(stat.S_IMODE(priv_dir.stat().st_mode), 0o700)

            priv_file = priv_dir / "db.sqlite3"
            priv_file.write_text("x", encoding="utf-8")
            os.chmod(priv_file, 0o644)
            harden_private_file(priv_file)
            self.assertEqual(stat.S_IMODE(priv_file.stat().st_mode), 0o600)

    def test_validate_pool_id(self) -> None:
        self.assertEqual(validate_pool_id("pool_codex_chatgpt"), "pool_codex_chatgpt")
        self.assertEqual(validate_pool_id(" custom_pool_2 "), "custom_pool_2")
        for bad in ("ab", "PoolUpper", "bad-hyphen", "123start", "a;drop table"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    validate_pool_id(bad)

    def test_validate_safe_note_accepts_short_operational_notes(self) -> None:
        self.assertIsNone(validate_safe_note(None))
        self.assertIsNone(validate_safe_note("   "))
        self.assertEqual(
            validate_safe_note("OpenClaw UI 확인 후 수동 기록 (99%)"),
            "OpenClaw UI 확인 후 수동 기록 (99%)",
        )

    def test_validate_safe_note_rejects_secrets_pii_urls_and_logs(self) -> None:
        rejected_notes = [
            "user.name@example.com",
            "see https://example.com/status",
            "Bearer abcdef123456",
            "authorization header leaked",
            "api_key=12345",
            "sk" + "-1234567890abcdef",
            "AIza" + "SyD1234567890abcdef",
            "ghp" + "_1234567890abcdef1234",
            "eyJhbG" + "ciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0",
            "code=oauthcode123&state=xyz",
            "A" * 32,
            "line1\nline2",
            "tab\tseparated",
            "한" * 121,
        ]
        for bad in rejected_notes:
            with self.subTest(bad=bad):
                with self.assertRaises(SecurityViolationError):
                    validate_safe_note(bad)


if __name__ == "__main__":
    unittest.main()
