"""Explicit validated manual quota snapshot parsing and normalization."""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta
from typing import Any, Sequence

from .models import (
    SOURCE_ALIAS_MAP,
    SOURCE_SPECS,
    WINDOW_DURATION_SECONDS,
    ValidatedSnapshotInput,
    ValidationError,
)
from .security import validate_pool_id, validate_safe_note
from .time_utils import format_iso_utc, parse_iso_utc, utc_now

_NUMERIC_PCT_RE = re.compile(r"^\d+(?:\.\d+)?$")


def normalize_source_name(source_raw: str) -> str:
    """Resolve user-supplied source alias to canonical source_id."""
    if not isinstance(source_raw, str) or not source_raw.strip():
        raise ValidationError("소스(--source)를 지정해야 합니다.")
    key = source_raw.strip().lower()
    canonical = SOURCE_ALIAS_MAP.get(key)
    if canonical is None:
        valid = ", ".join(sorted(SOURCE_SPECS.keys()))
        raise ValidationError(f"지원하지 않는 소스 '{source_raw}'입니다. (허용: {valid})")
    return canonical


def parse_remaining_pct(raw: Any) -> float:
    """Strictly parse a remaining quota percentage in [0.0, 100.0]."""
    if isinstance(raw, bool) or raw is None:
        raise ValidationError("잔여량 백분율은 0~100 범위의 숫자여야 합니다.")

    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        text = raw.strip()
        if text.endswith("%"):
            text = text[:-1].strip()
        if not _NUMERIC_PCT_RE.fullmatch(text):
            raise ValidationError(
                f"잔여량 백분율 형식이 올바르지 않습니다: '{raw}' (예: 69 또는 69.5%)"
            )
        val = float(text)
    else:
        raise ValidationError("잔여량 백분율은 숫자 또는 백분율 문자열이어야 합니다.")

    if not math.isfinite(val) or not (0.0 <= val <= 100.0):
        raise ValidationError(f"잔여량 백분율은 0.0~100.0 범위여야 합니다(입력: {val}).")
    return round(val, 4)


def parse_manual_entry_spec(raw: str) -> tuple[str, str, str | None]:
    """Parse compact `--entry WIN=PCT[@ISO_UTC]` specification."""
    if not isinstance(raw, str) or "=" not in raw:
        raise ValidationError(
            f"--entry 형식이 올바르지 않습니다: '{raw}' (형식: WIN=PCT 또는 WIN=PCT@ISO_UTC)"
        )
    win_part, rhs = raw.split("=", 1)
    if "@" in rhs:
        pct_part, reset_part = rhs.split("@", 1)
        if "@" in reset_part:
            raise ValidationError(f"--entry에 '@' 기호가 두 번 이상 포함되었습니다: '{raw}'")
        reset_raw: str | None = reset_part.strip()
    else:
        pct_part = rhs
        reset_raw = None

    return win_part.strip(), pct_part.strip(), reset_raw


def validate_manual_snapshot_input(
    source_raw: str,
    entries: Sequence[tuple[str, Any, str | None]],
    observed_at_raw: str | None = None,
    shared_pool_raw: str | None = None,
    note_raw: str | None = None,
    now_dt: datetime | None = None,
) -> list[ValidatedSnapshotInput]:
    """Validate manual snapshot inputs for OpenClaw Google, Codex/ChatGPT, or Gemini app."""
    canonical_source = normalize_source_name(source_raw)
    spec = SOURCE_SPECS[canonical_source]
    if "manual" not in spec.allowed_origins:
        raise ValidationError(
            f"소스 '{canonical_source}'은(는) 자동 수집 전용이므로 record-manual 명령으로 기록할 수 없습니다."
        )

    if not entries:
        raise ValidationError("최소 1개 이상의 한도 창(--window/--remaining 또는 --entry)을 입력해야 합니다.")

    reference_now = now_dt if now_dt is not None else utc_now()
    if observed_at_raw is not None and observed_at_raw.strip() != "":
        observed_dt = parse_iso_utc(observed_at_raw, "observed_at")
    else:
        observed_dt = reference_now

    if observed_dt > reference_now + timedelta(seconds=60):
        raise ValidationError(
            "observed_at은 현재 UTC 시각보다 60초를 초과하여 미래일 수 없습니다."
        )

    shared_pool_id = (
        spec.default_pool_id
        if shared_pool_raw is None or shared_pool_raw.strip() == ""
        else validate_pool_id(shared_pool_raw)
    )
    safe_note = validate_safe_note(note_raw)
    observed_at_str = format_iso_utc(observed_dt)

    seen_windows: set[str] = set()
    validated: list[ValidatedSnapshotInput] = []

    for window_raw, remaining_raw, reset_at_raw in entries:
        if not isinstance(window_raw, str) or not window_raw.strip():
            raise ValidationError("한도 창(window)이 비어 있습니다.")
        window = window_raw.strip().lower()
        if window not in WINDOW_DURATION_SECONDS:
            allowed_all = ", ".join(WINDOW_DURATION_SECONDS.keys())
            raise ValidationError(f"지원하지 않는 한도 창 '{window_raw}'입니다. (허용: {allowed_all})")
        if window not in spec.allowed_windows:
            allowed_src = ", ".join(spec.allowed_windows)
            raise ValidationError(
                f"소스 '{canonical_source}'에서는 한도 창 '{window}'을(를) 허용하지 않습니다. (허용: {allowed_src})"
            )
        if window in seen_windows:
            raise ValidationError(f"동일 명령 내 한도 창 '{window}'이(가) 중복 지정되었습니다.")
        seen_windows.add(window)

        remaining_pct = parse_remaining_pct(remaining_raw)

        reset_at_str: str | None = None
        if reset_at_raw is not None and reset_at_raw.strip() != "":
            reset_dt = parse_iso_utc(reset_at_raw, "reset_at")
            if reset_dt <= observed_dt:
                raise ValidationError(
                    "수동 스냅샷의 reset_at은 observed_at보다 이후 UTC 시각이어야 합니다."
                )
            reset_at_str = format_iso_utc(reset_dt)

        validated.append(
            ValidatedSnapshotInput(
                source=canonical_source,
                shared_pool_id=shared_pool_id,
                origin="manual",
                window=window,
                remaining_pct=remaining_pct,
                observed_at=observed_at_str,
                reset_at=reset_at_str,
                note=safe_note,
            )
        )

    return validated
