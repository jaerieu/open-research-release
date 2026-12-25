"""Read-only collector and parser for `agy usage` output."""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Callable

from .models import (
    SOURCE_SPECS,
    WINDOW_ORDER,
    AgyCollectionOutcome,
    AgyExecError,
    AgyParseError,
    ParsedQuotaMetric,
    ValidationError,
)
from .time_utils import format_iso_utc, parse_iso_utc, utc_now

AGY_GROUP_MAP: dict[str, str] = {
    "Gemini Models": "agy_gemini",
    "Claude and GPT models": "agy_claude_gpt",
}

AGY_WINDOW_MAP: dict[str, str] = {
    "Weekly Limit Remaining": "weekly",
    "Five Hour Limit Remaining": "5h",
}

EXPECTED_AGY_KEYS: frozenset[tuple[str, str]] = frozenset(
    (source_id, window)
    for source_id in ("agy_gemini", "agy_claude_gpt")
    for window in ("5h", "weekly")
)

_PCT_RE = re.compile(r"^(\d+(?:\.\d+)?)%$")


def parse_agy_usage_tab_output(stdout: str) -> list[ParsedQuotaMetric]:
    """Parse strict tab-separated `agy usage` lines into normalized metrics."""
    if not isinstance(stdout, str) or stdout.strip() == "":
        raise AgyParseError("agy_empty_output", "agy usage 출력이 비어 있습니다.")

    seen_keys: set[tuple[str, str]] = set()
    metrics: list[ParsedQuotaMetric] = []

    for raw_line in stdout.splitlines():
        line = raw_line.rstrip("\r")
        if line == "":
            continue

        parts = line.split("\t")
        if len(parts) not in (3, 4):
            raise AgyParseError(
                "agy_invalid_columns",
                f"탭 구분 열 개수가 올바르지 않습니다(3 또는 4 필요, 실제 {len(parts)}).",
            )

        group_name = parts[0]
        window_name = parts[1]
        pct_text = parts[2]
        reset_text = parts[3] if len(parts) == 4 else ""

        source_id = AGY_GROUP_MAP.get(group_name)
        if source_id is None:
            raise AgyParseError(
                "agy_unknown_group",
                "알 수 없는 agy 모델 그룹 행이 포함되었습니다.",
            )

        window = AGY_WINDOW_MAP.get(window_name)
        if window is None:
            raise AgyParseError(
                "agy_unknown_window",
                "알 수 없는 agy 한도 창(window) 행이 포함되었습니다.",
            )

        key = (source_id, window)
        if key in seen_keys:
            raise AgyParseError(
                "agy_duplicate_row",
                f"중복된 agy 한도 행이 발견되었습니다: {source_id}/{window}",
            )

        pct_match = _PCT_RE.fullmatch(pct_text)
        if not pct_match:
            raise AgyParseError(
                "agy_invalid_percentage",
                f"잔여량 백분율 형식이 올바르지 않습니다: {source_id}/{window}",
            )

        remaining_pct = float(pct_match.group(1))
        if not math.isfinite(remaining_pct) or not (0.0 <= remaining_pct <= 100.0):
            raise AgyParseError(
                "agy_invalid_percentage",
                f"잔여량 백분율이 0~100 범위를 벗어났습니다: {source_id}/{window}",
            )

        reset_at: str | None = None
        if reset_text != "":
            if reset_text != reset_text.strip():
                raise AgyParseError(
                    "agy_invalid_reset_utc",
                    f"리셋 시각 문자열에 불필요한 공백이 있습니다: {source_id}/{window}",
                )
            try:
                reset_dt = parse_iso_utc(reset_text, "reset_at")
            except ValidationError as exc:
                raise AgyParseError(
                    "agy_invalid_reset_utc",
                    f"리셋 시각 ISO UTC 형식이 올바르지 않습니다: {source_id}/{window}",
                ) from exc
            reset_at = format_iso_utc(reset_dt)

        seen_keys.add(key)
        metrics.append(
            ParsedQuotaMetric(
                source=source_id,
                shared_pool_id=SOURCE_SPECS[source_id].default_pool_id,
                window=window,
                remaining_pct=round(remaining_pct, 4),
                reset_at=reset_at,
            )
        )

    if seen_keys != EXPECTED_AGY_KEYS:
        raise AgyParseError(
            "agy_missing_expected_rows",
            "필수 agy 사용량 행(Gemini Models 및 Claude and GPT models 각 5h/weekly)이 누락되었습니다.",
        )

    source_rank = {"agy_gemini": 0, "agy_claude_gpt": 1}
    metrics.sort(key=lambda m: (source_rank.get(m.source, 99), WINDOW_ORDER.get(m.window, 99)))
    return metrics


def resolve_agy_binary(agy_bin: str = "agy") -> str:
    """Resolve executable path for `agy` without using a shell."""
    if not isinstance(agy_bin, str) or not agy_bin.strip():
        raise AgyExecError("agy_not_found", "agy 실행 파일 경로가 비어 있습니다.")

    candidate = agy_bin.strip()
    if os.sep in candidate:
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
        raise AgyExecError("agy_not_found", "지정된 agy 실행 파일을 찾을 수 없거나 실행 권한이 없습니다.")

    found = shutil.which(candidate)
    if found:
        return found

    if candidate == "agy":
        fallback = Path.home() / ".local" / "bin" / "agy"
        if fallback.is_file() and os.access(fallback, os.X_OK):
            return str(fallback)

    raise AgyExecError("agy_not_found", "PATH 및 기본 위치에서 agy 실행 파일을 찾을 수 없습니다.")


def collect_agy_usage(
    agy_bin: str = "agy",
    timeout_sec: float = 10.0,
    now_dt: datetime | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> AgyCollectionOutcome:
    """Invoke `agy usage` read-only with timeout and no shell; never retains raw logs."""
    if isinstance(timeout_sec, bool) or not isinstance(timeout_sec, (int, float)):
        raise ValidationError("timeout 값은 숫자(초)여야 합니다.")
    if not math.isfinite(float(timeout_sec)) or float(timeout_sec) <= 0.0 or float(timeout_sec) > 60.0:
        raise ValidationError("timeout 값은 0초 초과 60초 이하여야 합니다.")

    observed_dt = now_dt if now_dt is not None else utc_now()
    observed_at_str = format_iso_utc(observed_dt)

    try:
        resolved_bin = resolve_agy_binary(agy_bin)
    except AgyExecError as exc:
        return AgyCollectionOutcome(
            ok=False,
            record_state="error",
            error_code=exc.error_code,
            observed_at=observed_at_str,
        )

    minimal_env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
    }

    try:
        proc = runner(
            [resolved_bin, "usage"],
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(timeout_sec),
            check=False,
            env=minimal_env,
        )
    except subprocess.TimeoutExpired:
        return AgyCollectionOutcome(
            ok=False,
            record_state="error",
            error_code="agy_timeout",
            observed_at=observed_at_str,
        )
    except OSError:
        return AgyCollectionOutcome(
            ok=False,
            record_state="error",
            error_code="agy_exec_oserror",
            observed_at=observed_at_str,
        )

    if proc.returncode != 0:
        return AgyCollectionOutcome(
            ok=False,
            record_state="error",
            error_code="agy_nonzero_exit",
            observed_at=observed_at_str,
            exit_code=proc.returncode,
        )

    try:
        metrics = parse_agy_usage_tab_output(proc.stdout)
    except AgyParseError as exc:
        return AgyCollectionOutcome(
            ok=False,
            record_state="malformed",
            error_code=exc.error_code,
            observed_at=observed_at_str,
            exit_code=proc.returncode,
        )

    return AgyCollectionOutcome(
        ok=True,
        record_state="ok",
        error_code=None,
        observed_at=observed_at_str,
        metrics=metrics,
        exit_code=proc.returncode,
    )
