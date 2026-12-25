"""Strict ISO-8601 UTC timestamp parsing, formatting, and ordering helpers."""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone

from .models import ValidationError

ISO_UTC_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?(?:Z|\+00:00)$"
)


def parse_iso_utc(raw: str, field_name: str = "timestamp") -> datetime:
    """Parse an explicit ISO-8601 UTC timestamp (`Z` or `+00:00`)."""
    if not isinstance(raw, str):
        raise ValidationError(f"{field_name} 값은 문자열이어야 합니다.")

    text = raw.strip()
    if not ISO_UTC_RE.fullmatch(text):
        raise ValidationError(
            f"{field_name}은(는) ISO-8601 UTC 형식(예: 2026-12-17T01:30:00Z)이어야 합니다."
        )

    iso_norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(iso_norm)
    except ValueError as exc:
        raise ValidationError(f"{field_name} 날짜/시간이 유효하지 않습니다: {exc}") from exc

    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise ValidationError(f"{field_name}은(는) UTC(+00:00 또는 Z) 기준이어야 합니다.")

    return parsed.astimezone(timezone.utc)


def format_iso_utc(dt: datetime) -> str:
    """Format an aware datetime into canonical ISO-8601 UTC string."""
    if dt.tzinfo is None:
        raise ValidationError("시간대에 tzinfo가 없는 datetime은 직렬화할 수 없습니다.")
    utc_dt = dt.astimezone(timezone.utc)
    if utc_dt.microsecond == 0:
        return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def to_epoch_ms(dt: datetime) -> int:
    """Convert aware datetime to integer UTC epoch milliseconds."""
    if dt.tzinfo is None:
        raise ValidationError("epoch_ms 변환에는 tzinfo가 필요합니다.")
    utc_dt = dt.astimezone(timezone.utc)
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    delta = utc_dt - epoch
    return (
        delta.days * 86400 * 1000
        + delta.seconds * 1000
        + delta.microseconds // 1000
    )


def utc_now(override_iso: str | None = None) -> datetime:
    """Return current UTC time (or parse explicit deterministic `--now` timestamp)."""
    if override_iso is not None:
        return parse_iso_utc(override_iso, "now")
    return datetime.now(timezone.utc).replace(microsecond=0)


_EPOCH_SEC_MIN = 946_684_800       # 2000-01-01T00:00:00Z
_EPOCH_SEC_MAX = 7_258_118_400     # 2200-01-01T00:00:00Z
_EPOCH_MS_MIN = 946_684_800_000    # 2000-01-01T00:00:00.000Z
_EPOCH_MS_MAX = 7_258_118_400_000  # 2200-01-01T00:00:00.000Z


def normalize_timestamp_utc(raw: object, field_name: str = "timestamp") -> datetime:
    """Normalize epoch ms/s or offset-aware ISO-8601 timestamp into UTC datetime."""
    if raw is None or isinstance(raw, bool):
        raise ValidationError(f"{field_name} 타임스탬프가 비어 있거나 잘못된 타입입니다.")

    if isinstance(raw, (int, float)):
        num = float(raw)
        if not math.isfinite(num):
            raise ValidationError(f"{field_name} 타임스탬프가 유한한 숫자가 아닙니다.")

        if _EPOCH_MS_MIN <= num <= _EPOCH_MS_MAX:
            ms_int = raw if isinstance(raw, int) else int(round(num))
        elif _EPOCH_SEC_MIN <= num <= _EPOCH_SEC_MAX:
            ms_int = raw * 1000 if isinstance(raw, int) else int(round(num * 1000.0))
        else:
            raise ValidationError(f"{field_name} 유닉스 타임스탬프 범위가 올바르지 않습니다.")

        sec, msec = divmod(ms_int, 1000)
        return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=sec, milliseconds=msec)

    if isinstance(raw, str):
        text = raw.strip()
        if not text or "T" not in text or text.endswith("-00:00"):
            raise ValidationError(f"{field_name} ISO-8601 타임스탬프 형식이 올바르지 않습니다.")
        iso_norm = text[:-1] + "+00:00" if text.endswith("Z") else text
        try:
            parsed = datetime.fromisoformat(iso_norm)
        except ValueError as exc:
            raise ValidationError(f"{field_name} 날짜/시간이 유효하지 않습니다: {exc}") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValidationError(f"{field_name}에는 시간대 오프셋(Z 또는 +/-HH:MM)이 필요합니다.")
        return parsed.astimezone(timezone.utc)

    raise ValidationError(f"{field_name} 타임스탬프 타입을 해석할 수 없습니다.")
