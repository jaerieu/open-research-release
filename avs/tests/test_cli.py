"""End-to-end offline CLI tests for AVS Quota Manager (public release)."""
from __future__ import annotations
import hashlib, io, json, os, subprocess, sys, unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock
from avs_quota.cli import main
from tests.helpers import InProjectTempDir, PROJECT_ROOT


class CliEndToEndTests(unittest.TestCase):
    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = main(argv)
        return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_live_collection_commands_refused_offline_without_db_creation(self) -> None:
        with InProjectTempDir() as tmpdir:
            for argv in (
                ["collect-agy", "--db", str(tmpdir / "b1.sqlite3")],
                ["collect-openclaw", "--db", str(tmpdir / "b2.sqlite3")],
                ["status", "--collect-agy", "--db", str(tmpdir / "b3.sqlite3")],
                ["status", "--collect-openclaw", "--db", str(tmpdir / "b4.sqlite3")],
            ):
                rc, _, err = self._run_main(argv)
                self.assertEqual(rc, 2)
                self.assertIn("offline-only", err)
                self.assertFalse((tmpdir / argv[-1].split("/")[-1]).exists())

    def test_manual_workflow_status_recommend_and_history(self) -> None:
        with InProjectTempDir() as tmpdir:
            db_path = tmpdir / "cli.sqlite3"
            rc_man, out_man, _ = self._run_main([
                "record-manual", "--db", str(db_path), "--source", "codex_chatgpt",
                "--entry", "5h=72%@2026-12-17T05:00:00Z", "--entry", "weekly=90%",
                "--note", "Manual synthetic snapshot", "--now", "2026-12-17T01:06:00Z", "--json",
            ])
            self.assertEqual(rc_man, 0)
            self.assertEqual(len(json.loads(out_man)["recorded"]), 2)
            rc_st, out_st, _ = self._run_main(["status", "--db", str(db_path), "--now", "2026-12-17T01:10:00Z", "--json"])
            self.assertEqual(rc_st, 0)
            self.assertEqual(json.loads(out_st)["recommendations"]["verification"]["primary"]["shared_pool_id"], "pool_codex_chatgpt")
            rc_stale, out_stale, _ = self._run_main(["status", "--db", str(db_path), "--now", "2026-12-17T05:00:01Z", "--json"])
            self.assertEqual(rc_stale, 0)
            self.assertIsNone(json.loads(out_stale)["recommendations"]["coding"]["primary"])
            before_sha = hashlib.sha256(db_path.read_bytes()).hexdigest()
            with mock.patch("subprocess.run", side_effect=AssertionError("recommend must not run subprocesses")):
                rc_rec, out_rec, _ = self._run_main(["recommend", "--db", str(db_path), "--work-type", "verification", "--now", "2026-12-17T01:10:00Z", "--json"])
            self.assertEqual(rc_rec, 0)
            self.assertTrue(json.loads(out_rec)["read_only"])
            self.assertEqual(hashlib.sha256(db_path.read_bytes()).hexdigest(), before_sha)
            rc_hist, out_hist, _ = self._run_main(["history", "--db", str(db_path), "--source", "codex_chatgpt", "--limit", "5", "--json"])
            self.assertEqual(rc_hist, 0)
            self.assertEqual(json.loads(out_hist)["count"], 2)

    def test_cli_subprocess_and_error_exit_codes(self) -> None:
        with InProjectTempDir() as tmpdir:
            db_path = str(tmpdir / "sub.sqlite3")
            proc_ok = subprocess.run([sys.executable, str(PROJECT_ROOT / "avs_quota_cli.py"), "status", "--db", db_path, "--json"], cwd=str(PROJECT_ROOT), capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, check=False)
            self.assertEqual(proc_ok.returncode, 0)
            rc_bad_db, _, _ = self._run_main(["status", "--db", "/tmp/outside.sqlite3"])
            self.assertEqual(rc_bad_db, 2)
            rc_bad_note, _, err_bad_note = self._run_main(["record-manual", "--db", db_path, "--source", "gemini_app", "--window", "daily", "--remaining", "90%", "--note", "Bearer " + "sk" + "-secret1234567890", "--json"])
            self.assertEqual(rc_bad_note, 2)
            self.assertEqual(json.loads(err_bad_note)["error_type"], "SecurityViolationError")


if __name__ == "__main__":
    unittest.main()
