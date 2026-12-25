"""Test helpers confined strictly within avs-quota-manager/.test_tmp/."""

from __future__ import annotations

import os
import shutil
import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

TEST_TMP_BASE = PROJECT_ROOT / ".test_tmp"


class InProjectTempDir:
    """Context manager creating a temporary directory strictly inside PROJECT_ROOT."""

    def __init__(self) -> None:
        TEST_TMP_BASE.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = TEST_TMP_BASE / f"case_{uuid.uuid4().hex[:12]}"
        self.path.mkdir(parents=True, exist_ok=True, mode=0o700)

    def __enter__(self) -> Path:
        return self.path

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.cleanup()

    def cleanup(self) -> None:
        shutil.rmtree(self.path, ignore_errors=True)
        if TEST_TMP_BASE.exists():
            try:
                if not any(TEST_TMP_BASE.iterdir()):
                    TEST_TMP_BASE.rmdir()
            except OSError:
                pass


def write_fake_agy_script(dir_path: Path, script_body: str, name: str = "fake_agy.py") -> Path:
    """Create an executable mock agy script inside the test directory."""
    script_path = dir_path / name
    script_path.write_text(script_body, encoding="utf-8")
    os.chmod(script_path, 0o755)
    return script_path


def write_fake_openclaw_script(dir_path: Path, script_body: str, name: str = "fake_openclaw.py") -> Path:
    """Create an executable mock openclaw script inside the test directory."""
    script_path = dir_path / name
    script_path.write_text(script_body, encoding="utf-8")
    os.chmod(script_path, 0o755)
    return script_path
