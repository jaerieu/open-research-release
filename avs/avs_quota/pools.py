"""Window freshness evaluation and conservative shared-pool deduplication."""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

from .models import (
    DEFAULT_LIVE_MAX_AGE_SEC,
    DEFAULT_MANUAL_MAX_AGE_SEC,
    INELIGIBLE_STATUSES,
    LOW_QUOTA_THRESHOLD_PCT,
    POOL_SPECS,
    SOURCE_SPECS,
    STATUS_LABELS_KO,
    STATUS_SEVERITY,
    WINDOW_LABELS_KO,
    WINDOW_ORDER,
    HealthStatus,
    SharedPoolEvaluation,
    SourceEvaluation,
    StoredSnapshot,
    TransitionInfo,
    WindowEvaluation,
)
from .time_utils import parse_iso_utc


def evaluate_window_snapshot(
    latest_snap: StoredSnapshot,
    transition: TransitionInfo | None,
    now_dt: datetime,
    max_age_sec: int,
) -> WindowEvaluation:
    """Evaluate a single window's latest snapshot into a normalized HealthStatus."""
    obs_dt = parse_iso_utc(latest_snap.observed_at, "observed_at")
    age_sec_float = (now_dt - obs_dt).total_seconds()
    age_seconds = int(round(age_sec_float))

    status: str
    reason_code: str

    if latest_snap.record_state == "malformed":
        status = HealthStatus.MALFORMED.value
        reason_code = latest_snap.error_code or "malformed_snapshot"
    elif latest_snap.record_state == "error":
        if latest_snap.error_code in (
            "openclaw_stale_updated_at",
            "openclaw_reset_window_passed",
        ):
            status = HealthStatus.STALE.value
        else:
            status = HealthStatus.UNKNOWN.value
        reason_code = latest_snap.error_code or "collection_error"
    else:
        if age_sec_float < -60.0:
            status = HealthStatus.MALFORMED.value
            reason_code = "future_timestamp"
        elif latest_snap.reset_at is not None and now_dt >= parse_iso_utc(latest_snap.reset_at, "reset_at"):
            status = HealthStatus.STALE.value
            reason_code = "reset_window_passed"
        elif age_sec_float > float(max_age_sec):
            status = HealthStatus.STALE.value
            reason_code = "ttl_expired"
        elif latest_snap.remaining_pct is None:
            status = HealthStatus.MALFORMED.value
            reason_code = "missing_remaining_pct"
        elif latest_snap.remaining_pct <= 0.0:
            status = HealthStatus.EXHAUSTED.value
            reason_code = "quota_zero"
        elif latest_snap.remaining_pct < LOW_QUOTA_THRESHOLD_PCT:
            status = HealthStatus.LOW.value
            reason_code = "low_remaining_quota"
        else:
            status = HealthStatus.HEALTHY.value
            reason_code = "ok"

    return WindowEvaluation(
        source=latest_snap.source,
        window=latest_snap.window,
        window_label_ko=WINDOW_LABELS_KO.get(latest_snap.window, latest_snap.window),
        status=status,
        status_label_ko=STATUS_LABELS_KO[status],
        reason_code=reason_code,
        record_state=latest_snap.record_state,
        remaining_pct=latest_snap.remaining_pct,
        observed_at=latest_snap.observed_at,
        recorded_at=latest_snap.recorded_at,
        reset_at=latest_snap.reset_at,
        age_seconds=age_seconds,
        max_age_seconds=max_age_sec,
        shared_pool_id=latest_snap.shared_pool_id,
        transition=transition,
        note=latest_snap.note,
    )


def evaluate_all_sources(
    latest_by_source_window: dict[tuple[str, str], tuple[StoredSnapshot, TransitionInfo | None]],
    now_dt: datetime,
    live_max_age_sec: int = DEFAULT_LIVE_MAX_AGE_SEC,
    manual_max_age_sec: int = DEFAULT_MANUAL_MAX_AGE_SEC,
) -> list[SourceEvaluation]:
    """Evaluate all primary canonical sources plus any recorded sub-surfaces."""
    recorded_sources = {src for (src, _win) in latest_by_source_window.keys()}

    ordered_sources: list[str] = []
    for source_id, spec in SOURCE_SPECS.items():
        if spec.primary_surface or source_id in recorded_sources:
            ordered_sources.append(source_id)

    for extra_src in sorted(recorded_sources):
        if extra_src not in SOURCE_SPECS:
            ordered_sources.append(extra_src)

    evaluations: list[SourceEvaluation] = []
    for source_id in ordered_sources:
        spec = SOURCE_SPECS.get(source_id)
        if spec is None:
            # Corrupted unknown source row from tampered DB -> always malformed.
            corrupt_snaps = [
                pair[0] for (s, _w), pair in latest_by_source_window.items() if s == source_id
            ]
            win_evals = [
                evaluate_window_snapshot(snap, None, now_dt, manual_max_age_sec)
                for snap in corrupt_snaps
            ]
            evaluations.append(
                SourceEvaluation(
                    source=source_id,
                    label_ko=f"손상된 소스({source_id})",
                    origin="manual",
                    active_pool_id="pool_corrupted",
                    has_snapshots=True,
                    status=HealthStatus.MALFORMED.value,
                    status_label_ko=STATUS_LABELS_KO[HealthStatus.MALFORMED.value],
                    reason_code="db_row_corrupted",
                    eligible=False,
                    effective_remaining_pct=None,
                    latest_observed_at=None,
                    latest_recorded_at=None,
                    windows=win_evals,
                )
            )
            continue

        max_age_sec = live_max_age_sec if spec.origin == "live_agy" else manual_max_age_sec
        matching = [
            (win, snap, trans)
            for (src, win), (snap, trans) in latest_by_source_window.items()
            if src == source_id
        ]
        matching.sort(key=lambda item: WINDOW_ORDER.get(item[0], 99))

        if not matching:
            evaluations.append(
                SourceEvaluation(
                    source=source_id,
                    label_ko=spec.label_ko,
                    origin=spec.origin,
                    active_pool_id=spec.default_pool_id,
                    has_snapshots=False,
                    status=HealthStatus.UNKNOWN.value,
                    status_label_ko=STATUS_LABELS_KO[HealthStatus.UNKNOWN.value],
                    reason_code="no_snapshot",
                    eligible=False,
                    effective_remaining_pct=None,
                    latest_observed_at=None,
                    latest_recorded_at=None,
                    windows=[],
                )
            )
            continue

        window_evals: list[WindowEvaluation] = []
        raw_snaps: list[StoredSnapshot] = []
        for _win, snap, trans in matching:
            raw_snaps.append(snap)
            win_max_age = live_max_age_sec if snap.origin in ("live_agy", "live_openclaw") else manual_max_age_sec
            window_evals.append(evaluate_window_snapshot(snap, trans, now_dt, win_max_age))

        newest_snap = max(raw_snaps, key=lambda s: (s.observed_at_ms, s.id))
        newest_recorded_snap = max(raw_snaps, key=lambda s: (s.recorded_at_ms, s.id))
        active_pool_id = newest_snap.shared_pool_id

        present_windows = {w.window for w in window_evals}
        missing_required = [rw for rw in spec.required_windows if rw not in present_windows]

        if missing_required:
            source_status = HealthStatus.MALFORMED.value
            reason_code = "missing_required_window"
            eligible = False
            effective_pct: float | None = None
        else:
            worst_window = max(
                window_evals,
                key=lambda w: (
                    STATUS_SEVERITY[w.status],
                    -(w.remaining_pct if w.remaining_pct is not None else -1.0),
                ),
            )
            source_status = worst_window.status
            reason_code = worst_window.reason_code
            eligible = source_status not in INELIGIBLE_STATUSES
            if eligible:
                pcts = [w.remaining_pct for w in window_evals if w.remaining_pct is not None]
                effective_pct = min(pcts) if pcts else None
            elif source_status == HealthStatus.EXHAUSTED.value:
                effective_pct = 0.0
            else:
                effective_pct = None

        evaluations.append(
            SourceEvaluation(
                source=source_id,
                label_ko=spec.label_ko,
                origin=newest_snap.origin,
                active_pool_id=active_pool_id,
                has_snapshots=True,
                status=source_status,
                status_label_ko=STATUS_LABELS_KO[source_status],
                reason_code=reason_code,
                eligible=eligible,
                effective_remaining_pct=effective_pct,
                latest_observed_at=newest_snap.observed_at,
                latest_recorded_at=newest_recorded_snap.recorded_at,
                windows=window_evals,
            )
        )

    return evaluations


def evaluate_shared_pools(source_evals: Sequence[SourceEvaluation]) -> list[SharedPoolEvaluation]:
    """Conservatively aggregate sources by shared_pool_id (worst status & min remaining)."""
    grouped: dict[str, list[SourceEvaluation]] = {}
    for src_eval in source_evals:
        grouped.setdefault(src_eval.active_pool_id, []).append(src_eval)

    ordered_pool_ids: list[str] = list(POOL_SPECS.keys())
    for pool_id in sorted(grouped.keys()):
        if pool_id not in POOL_SPECS:
            ordered_pool_ids.append(pool_id)

    pool_evals: list[SharedPoolEvaluation] = []
    for pool_id in ordered_pool_ids:
        spec = POOL_SPECS.get(pool_id)
        members = grouped.get(pool_id, [])
        label_ko = spec.label_ko if spec else f"사용자 지정 공유 풀 ({pool_id})"
        models_summary = (
            spec.models_summary
            if spec
            else (", ".join(m.label_ko for m in members) if members else "미지정")
        )

        member_sources = [m.source for m in members]
        recorded = [m for m in members if m.has_snapshots]
        unrecorded = [m for m in members if not m.has_snapshots]
        recorded_sources = [m.source for m in recorded]
        unrecorded_sources = [m.source for m in unrecorded]

        if not recorded:
            pool_evals.append(
                SharedPoolEvaluation(
                    pool_id=pool_id,
                    label_ko=label_ko,
                    models_summary=models_summary,
                    status=HealthStatus.UNKNOWN.value,
                    status_label_ko=STATUS_LABELS_KO[HealthStatus.UNKNOWN.value],
                    reason_code="no_pool_snapshots",
                    eligible=False,
                    effective_remaining_pct=None,
                    dedup_applied=False,
                    member_sources=member_sources,
                    recorded_sources=recorded_sources,
                    unrecorded_sources=unrecorded_sources,
                    bottleneck_source=None,
                    bottleneck_window=None,
                    nearest_reset_at=None,
                    latest_observed_at=None,
                )
            )
            continue

        worst_member = max(
            recorded,
            key=lambda m: (
                STATUS_SEVERITY[m.status],
                -(m.effective_remaining_pct if m.effective_remaining_pct is not None else -1.0),
            ),
        )
        pool_status = worst_member.status
        pool_reason = worst_member.reason_code
        eligible = pool_status not in INELIGIBLE_STATUSES

        all_windows = [w for m in recorded for w in m.windows]
        bottleneck_source: str | None = None
        bottleneck_window: str | None = None

        if eligible:
            pct_candidates = [
                m.effective_remaining_pct for m in recorded if m.effective_remaining_pct is not None
            ]
            effective_pct: float | None = min(pct_candidates) if pct_candidates else None
            if all_windows:
                bottleneck_win = min(
                    all_windows,
                    key=lambda w: (
                        w.remaining_pct if w.remaining_pct is not None else 999.0,
                        -STATUS_SEVERITY[w.status],
                        WINDOW_ORDER.get(w.window, 99),
                    ),
                )
                bottleneck_source = bottleneck_win.source
                bottleneck_window = bottleneck_win.window
        else:
            effective_pct = 0.0 if pool_status == HealthStatus.EXHAUSTED.value else None
            worst_wins = [w for w in worst_member.windows if w.status == pool_status]
            if worst_wins:
                target_win = min(
                    worst_wins,
                    key=lambda w: (
                        w.remaining_pct if w.remaining_pct is not None else -1.0,
                        WINDOW_ORDER.get(w.window, 99),
                    ),
                )
                bottleneck_source = target_win.source
                bottleneck_window = target_win.window
            else:
                bottleneck_source = worst_member.source

        reset_dts = [
            (parse_iso_utc(w.reset_at, "reset_at"), w.reset_at)
            for w in all_windows
            if w.reset_at is not None
        ]
        nearest_reset_at = min(reset_dts, key=lambda pair: pair[0])[1] if reset_dts else None

        obs_dts = [
            (parse_iso_utc(m.latest_observed_at, "latest_observed_at"), m.latest_observed_at)
            for m in recorded
            if m.latest_observed_at is not None
        ]
        latest_observed_at = max(obs_dts, key=lambda pair: pair[0])[1] if obs_dts else None

        pool_evals.append(
            SharedPoolEvaluation(
                pool_id=pool_id,
                label_ko=label_ko,
                models_summary=models_summary,
                status=pool_status,
                status_label_ko=STATUS_LABELS_KO[pool_status],
                reason_code=pool_reason,
                eligible=eligible,
                effective_remaining_pct=effective_pct,
                dedup_applied=len(recorded) > 1,
                member_sources=member_sources,
                recorded_sources=recorded_sources,
                unrecorded_sources=unrecorded_sources,
                bottleneck_source=bottleneck_source,
                bottleneck_window=bottleneck_window,
                nearest_reset_at=nearest_reset_at,
                latest_observed_at=latest_observed_at,
            )
        )

    return pool_evals
