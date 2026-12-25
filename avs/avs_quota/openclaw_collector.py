"""Read-only collector and strict parser for `openclaw status --usage --json`."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from .models import (
    DEFAULT_LIVE_MAX_AGE_SEC,
    SOURCE_SPECS,
    WINDOW_ORDER,
    OpenClawCollectionOutcome,
    OpenClawExecError,
    OpenClawProviderOutcome,
    ParsedQuotaMetric,
    ValidationError,
)
from .time_utils import format_iso_utc, normalize_timestamp_utc, utc_now

DEFAULT_OPENCLAW_TIMEOUT_SEC = 60.0


@dataclass(frozen=True)
class _OpenClawProviderSpec:
    provider: str
    source_id: str
    window_map: dict[str, str]
    required_windows: frozenset[str]


TRACKED_OPENCLAW_PROVIDERS: dict[str, _OpenClawProviderSpec] = {
    "google": _OpenClawProviderSpec(
        provider="google",
        source_id="openclaw_google",
        window_map={"Monthly allowance": "monthly"},
        required_windows=frozenset({"monthly"}),
    ),
    "openai": _OpenClawProviderSpec(
        provider="openai",
        source_id="openclaw_openai",
        window_map={"5h": "5h", "Week": "weekly"},
        required_windows=frozenset({"5h", "weekly"}),
    ),
}

_PROVIDER_ORDER: tuple[str, ...] = ("google", "openai")


def _all_providers_failed(
    record_state: str,
    error_code: str,
    evaluated_at_str: str,
    usage_updated_at: str | None = None,
    exit_code: int | None = None,
) -> OpenClawCollectionOutcome:
    providers = [
        OpenClawProviderOutcome(
            provider=prov,
            source=TRACKED_OPENCLAW_PROVIDERS[prov].source_id,
            shared_pool_id=SOURCE_SPECS[TRACKED_OPENCLAW_PROVIDERS[prov].source_id].default_pool_id,
            ok=False,
            record_state=record_state,
            error_code=error_code,
            observed_at=evaluated_at_str,
            metrics=[],
        )
        for prov in _PROVIDER_ORDER
    ]
    return OpenClawCollectionOutcome(
        ok=False,
        partial=False,
        record_state=record_state,
        error_code=error_code,
        evaluated_at=evaluated_at_str,
        usage_updated_at=usage_updated_at,
        providers=providers,
        exit_code=exit_code,
    )


def _failed_provider(
    spec: _OpenClawProviderSpec,
    record_state: str,
    error_code: str,
    evaluated_at_str: str,
) -> OpenClawProviderOutcome:
    return OpenClawProviderOutcome(
        provider=spec.provider,
        source=spec.source_id,
        shared_pool_id=SOURCE_SPECS[spec.source_id].default_pool_id,
        ok=False,
        record_state=record_state,
        error_code=error_code,
        observed_at=evaluated_at_str,
        metrics=[],
    )


def _evaluate_provider_entry(
    spec: _OpenClawProviderSpec,
    entries: list[dict[str, Any]],
    updated_dt: datetime,
    updated_at_str: str,
    now_dt: datetime,
    evaluated_at_str: str,
) -> OpenClawProviderOutcome:
    """Validate and extract whitelisted numeric quota metrics for a single tracked provider."""
    if not entries:
        return _failed_provider(spec, "error", "openclaw_missing_provider", evaluated_at_str)
    if len(entries) > 1:
        return _failed_provider(spec, "malformed", "openclaw_duplicate_provider", evaluated_at_str)

    item = entries[0]
    if item.get("error") not in (None, "", False):
        # Never copy or inspect raw provider error strings (may include identifiers/details).
        return _failed_provider(spec, "error", "openclaw_provider_error", evaluated_at_str)

    windows_raw = item.get("windows")
    if not isinstance(windows_raw, list) or not windows_raw:
        return _failed_provider(spec, "malformed", "openclaw_missing_windows", evaluated_at_str)

    seen_windows: set[str] = set()
    metrics: list[ParsedQuotaMetric] = []
    pool_id = SOURCE_SPECS[spec.source_id].default_pool_id

    for w in windows_raw:
        if not isinstance(w, dict):
            return _failed_provider(spec, "malformed", "openclaw_invalid_window_entry", evaluated_at_str)

        raw_label = w.get("label")
        if not isinstance(raw_label, str) or raw_label.strip() == "":
            return _failed_provider(spec, "malformed", "openclaw_invalid_window_entry", evaluated_at_str)

        canonical_win = spec.window_map.get(raw_label)
        if canonical_win is None:
            return _failed_provider(spec, "malformed", "openclaw_unknown_window", evaluated_at_str)

        if canonical_win in seen_windows:
            return _failed_provider(spec, "malformed", "openclaw_duplicate_window", evaluated_at_str)

        used_raw = w.get("usedPercent")
        if used_raw is None or isinstance(used_raw, bool) or not isinstance(used_raw, (int, float)):
            return _failed_provider(spec, "malformed", "openclaw_invalid_used_percent", evaluated_at_str)

        used_val = float(used_raw)
        if not math.isfinite(used_val):
            return _failed_provider(spec, "malformed", "openclaw_invalid_used_percent", evaluated_at_str)
        if not (0.0 <= used_val <= 100.0):
            return _failed_provider(spec, "malformed", "openclaw_out_of_range_percent", evaluated_at_str)

        remaining_pct = round(100.0 - used_val, 4)

        reset_raw = w.get("resetAt")
        reset_at_str: str | None = None
        if reset_raw is not None:
            try:
                reset_dt = normalize_timestamp_utc(reset_raw, "resetAt")
            except ValidationError:
                return _failed_provider(spec, "malformed", "openclaw_invalid_reset_at", evaluated_at_str)

            if reset_dt <= updated_dt or reset_dt <= now_dt:
                return _failed_provider(
                    spec,
                    "error",
                    "openclaw_reset_window_passed",
                    evaluated_at_str,
                )
            reset_at_str = format_iso_utc(reset_dt)

        seen_windows.add(canonical_win)
        metrics.append(
            ParsedQuotaMetric(
                source=spec.source_id,
                shared_pool_id=pool_id,
                window=canonical_win,
                remaining_pct=remaining_pct,
                reset_at=reset_at_str,
            )
        )

    if seen_windows != spec.required_windows:
        return _failed_provider(spec, "malformed", "openclaw_missing_expected_window", evaluated_at_str)

    metrics.sort(key=lambda m: WINDOW_ORDER.get(m.window, 99))
    return OpenClawProviderOutcome(
        provider=spec.provider,
        source=spec.source_id,
        shared_pool_id=pool_id,
        ok=True,
        record_state="ok",
        error_code=None,
        observed_at=updated_at_str,
        metrics=metrics,
    )


def parse_openclaw_usage_json(
    stdout: str,
    now_dt: datetime,
    max_age_sec: int = DEFAULT_LIVE_MAX_AGE_SEC,
    exit_code: int | None = None,
) -> OpenClawCollectionOutcome:
    """Strictly parse `openclaw status --usage --json` while isolating provider failures and keeping zero PII."""
    if isinstance(max_age_sec, bool) or not isinstance(max_age_sec, int) or max_age_sec <= 0:
        raise ValidationError("max_age_sec는 1 이상의 정수여야 합니다.")

    evaluated_at_str = format_iso_utc(now_dt)

    if not isinstance(stdout, str) or stdout.strip() == "":
        return _all_providers_failed(
            "malformed", "openclaw_empty_output", evaluated_at_str, exit_code=exit_code
        )

    try:
        root = json.loads(stdout)
    except (ValueError, TypeError):
        return _all_providers_failed(
            "malformed", "openclaw_invalid_json", evaluated_at_str, exit_code=exit_code
        )

    if not isinstance(root, dict):
        return _all_providers_failed(
            "malformed", "openclaw_invalid_json", evaluated_at_str, exit_code=exit_code
        )

    usage = root.get("usage")
    if not isinstance(usage, dict):
        return _all_providers_failed(
            "malformed", "openclaw_missing_usage", evaluated_at_str, exit_code=exit_code
        )

    try:
        updated_dt = normalize_timestamp_utc(usage.get("updatedAt"), "usage.updatedAt")
    except ValidationError:
        return _all_providers_failed(
            "malformed", "openclaw_invalid_updated_at", evaluated_at_str, exit_code=exit_code
        )

    updated_at_str = format_iso_utc(updated_dt)
    if updated_dt > now_dt + timedelta(seconds=60):
        return _all_providers_failed(
            "malformed",
            "openclaw_future_updated_at",
            evaluated_at_str,
            usage_updated_at=updated_at_str,
            exit_code=exit_code,
        )

    if (now_dt - updated_dt).total_seconds() > float(max_age_sec):
        return _all_providers_failed(
            "error",
            "openclaw_stale_updated_at",
            evaluated_at_str,
            usage_updated_at=updated_at_str,
            exit_code=exit_code,
        )

    providers_raw = usage.get("providers")
    if not isinstance(providers_raw, list):
        return _all_providers_failed(
            "malformed",
            "openclaw_invalid_providers",
            evaluated_at_str,
            usage_updated_at=updated_at_str,
            exit_code=exit_code,
        )

    grouped: dict[str, list[dict[str, Any]]] = {prov: [] for prov in _PROVIDER_ORDER}
    for entry in providers_raw:
        if not isinstance(entry, dict):
            return _all_providers_failed(
                "malformed",
                "openclaw_invalid_provider_entry",
                evaluated_at_str,
                usage_updated_at=updated_at_str,
                exit_code=exit_code,
            )
        prov_id = entry.get("provider")
        if not isinstance(prov_id, str) or prov_id.strip() == "":
            return _all_providers_failed(
                "malformed",
                "openclaw_invalid_provider_entry",
                evaluated_at_str,
                usage_updated_at=updated_at_str,
                exit_code=exit_code,
            )
        if prov_id in grouped:
            grouped[prov_id].append(entry)

    provider_outcomes = [
        _evaluate_provider_entry(
            spec=TRACKED_OPENCLAW_PROVIDERS[prov],
            entries=grouped[prov],
            updated_dt=updated_dt,
            updated_at_str=updated_at_str,
            now_dt=now_dt,
            evaluated_at_str=evaluated_at_str,
        )
        for prov in _PROVIDER_ORDER
    ]

    all_ok = all(p.ok for p in provider_outcomes)
    any_ok = any(p.ok for p in provider_outcomes)
    partial = any_ok and not all_ok

    if all_ok:
        record_state = "ok"
        top_error: str | None = None
    elif partial:
        record_state = "partial"
        top_error = next(p.error_code for p in provider_outcomes if not p.ok)
    else:
        has_malformed = any(p.record_state == "malformed" for p in provider_outcomes)
        record_state = "malformed" if has_malformed else "error"
        top_error = provider_outcomes[0].error_code

    return OpenClawCollectionOutcome(
        ok=all_ok,
        partial=partial,
        record_state=record_state,
        error_code=top_error,
        evaluated_at=evaluated_at_str,
        usage_updated_at=updated_at_str,
        providers=provider_outcomes,
        exit_code=exit_code,
    )


def resolve_openclaw_binary(openclaw_bin: str = "openclaw") -> str:
    """Resolve executable path for `openclaw` without invoking a shell or reading auth/config files."""
    if not isinstance(openclaw_bin, str) or not openclaw_bin.strip():
        raise OpenClawExecError("openclaw_not_found", "openclaw 실행 파일 경로가 비어 있습니다.")

    candidate = openclaw_bin.strip()
    if os.sep in candidate:
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
        raise OpenClawExecError(
            "openclaw_not_found",
            "지정된 openclaw 실행 파일을 찾을 수 없거나 실행 권한이 없습니다.",
        )

    found = shutil.which(candidate)
    if found:
        return found

    if candidate == "openclaw":
        for fallback in (
            Path.home() / ".local" / "bin" / "openclaw",
            Path.home() / ".npm-global" / "bin" / "openclaw",
        ):
            if fallback.is_file() and os.access(fallback, os.X_OK):
                return str(fallback)

    raise OpenClawExecError(
        "openclaw_not_found",
        "PATH 및 기본 위치에서 openclaw 실행 파일을 찾을 수 없습니다.",
    )


def _build_safe_subprocess_env(resolved_bin: str) -> dict[str, str]:
    """Build a minimal safe environment preserving binary runtime PATH without leaking unrelated secrets."""
    bin_dir = str(Path(resolved_bin).parent)
    existing_path = os.environ.get("PATH", "")
    path_parts = [p for p in existing_path.split(os.pathsep) if p] if existing_path else []
    if bin_dir and bin_dir not in path_parts:
        path_value = os.pathsep.join([bin_dir, *path_parts])
    else:
        path_value = existing_path

    env: dict[str, str] = {
        "PATH": path_value,
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "NO_COLOR": "1",
    }
    for key in (
        "HOME",
        "USER",
        "LOGNAME",
        "XDG_RUNTIME_DIR",
        "XDG_CONFIG_HOME",
        "XDG_STATE_HOME",
        "TMPDIR",
    ):
        val = os.environ.get(key)
        if val is not None:
            env[key] = val
    return env


def collect_openclaw_usage(
    openclaw_bin: str = "openclaw",
    timeout_sec: float = DEFAULT_OPENCLAW_TIMEOUT_SEC,
    max_age_sec: int = DEFAULT_LIVE_MAX_AGE_SEC,
    now_dt: datetime | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> OpenClawCollectionOutcome:
    """Invoke `openclaw status --usage --json` read-only with timeout and no shell; never retains raw logs/PII."""
    if isinstance(timeout_sec, bool) or not isinstance(timeout_sec, (int, float)):
        raise ValidationError("timeout 값은 숫자(초)여야 합니다.")
    if not math.isfinite(float(timeout_sec)) or float(timeout_sec) <= 0.0 or float(timeout_sec) > 60.0:
        raise ValidationError("timeout 값은 0초 초과 60초 이하여야 합니다.")
    if isinstance(max_age_sec, bool) or not isinstance(max_age_sec, int) or max_age_sec <= 0:
        raise ValidationError("max_age_sec는 1 이상의 정수여야 합니다.")

    try:
        resolved_bin = resolve_openclaw_binary(openclaw_bin)
    except OpenClawExecError as exc:
        ref_now = now_dt if now_dt is not None else utc_now()
        return _all_providers_failed("error", exc.error_code, format_iso_utc(ref_now))

    safe_env = _build_safe_subprocess_env(resolved_bin)

    try:
        proc = runner(
            [resolved_bin, "status", "--usage", "--json"],
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(timeout_sec),
            check=False,
            env=safe_env,
        )
    except subprocess.TimeoutExpired:
        ref_now = now_dt if now_dt is not None else utc_now()
        return _all_providers_failed("error", "openclaw_timeout", format_iso_utc(ref_now))
    except OSError:
        ref_now = now_dt if now_dt is not None else utc_now()
        return _all_providers_failed("error", "openclaw_exec_oserror", format_iso_utc(ref_now))

    ref_now = now_dt if now_dt is not None else utc_now()
    evaluated_at_str = format_iso_utc(ref_now)

    if proc.returncode != 0:
        return _all_providers_failed(
            "error",
            "openclaw_nonzero_exit",
            evaluated_at_str,
            exit_code=proc.returncode,
        )

    return parse_openclaw_usage_json(
        proc.stdout,
        now_dt=ref_now,
        max_age_sec=max_age_sec,
        exit_code=proc.returncode,
    )
