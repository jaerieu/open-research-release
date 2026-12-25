"""Work-type recommendation engine (advisory only; never dispatches tasks)."""

from __future__ import annotations

from typing import Sequence

from .models import (
    INELIGIBLE_STATUSES,
    STATUS_LABELS_KO,
    WINDOW_LABELS_KO,
    WORK_TYPE_SPECS,
    ExcludedPoolInfo,
    HealthStatus,
    RecommendationCandidate,
    SharedPoolEvaluation,
    ValidationError,
    WorkRecommendation,
)

WORK_AFFINITY: dict[str, dict[str, float]] = {
    "orchestration": {
        "pool_openclaw_google": 1.00,
        "pool_agy_gemini": 0.95,
        "pool_agy_claude_gpt": 0.90,
        "pool_codex_chatgpt": 0.85,
        "pool_gemini_app": 0.60,
    },
    "coding": {
        "pool_agy_gemini": 1.00,
        "pool_agy_claude_gpt": 0.95,
        "pool_codex_chatgpt": 0.92,
        "pool_openclaw_google": 0.82,
        "pool_gemini_app": 0.45,
    },
    "verification": {
        "pool_codex_chatgpt": 1.00,
        "pool_agy_claude_gpt": 0.96,
        "pool_agy_gemini": 0.80,
        "pool_openclaw_google": 0.78,
        "pool_gemini_app": 0.50,
    },
    "research": {
        "pool_openclaw_google": 1.00,
        "pool_gemini_app": 0.88,
        "pool_agy_gemini": 0.84,
        "pool_codex_chatgpt": 0.80,
        "pool_agy_claude_gpt": 0.72,
    },
    "lightweight": {
        "pool_openclaw_google": 1.00,
        "pool_agy_gemini": 0.92,
        "pool_gemini_app": 0.85,
        "pool_codex_chatgpt": 0.65,
        "pool_agy_claude_gpt": 0.50,
    },
}


def validate_work_type(work_type: str) -> str:
    """Validate and normalize a supported work type."""
    if not isinstance(work_type, str) or not work_type.strip():
        raise ValidationError("작업 유형(--work-type)을 지정해야 합니다.")
    normalized = work_type.strip().lower()
    if normalized not in WORK_TYPE_SPECS:
        valid = ", ".join(WORK_TYPE_SPECS.keys())
        raise ValidationError(f"지원하지 않는 작업 유형 '{work_type}'입니다. (허용: {valid})")
    return normalized


def _format_pool_brief(candidate: RecommendationCandidate) -> str:
    win_ko = (
        WINDOW_LABELS_KO.get(candidate.bottleneck_window, candidate.bottleneck_window)
        if candidate.bottleneck_window
        else "기준 창"
    )
    return (
        f"{candidate.label_ko}({candidate.shared_pool_id}, "
        f"실효 잔여 {candidate.effective_remaining_pct:g}%[{win_ko}], "
        f"적합도 {candidate.affinity_score:.2f}, 총점 {candidate.total_score:.3f})"
    )


def recommend_for_work_type(
    work_type: str,
    pool_evals: Sequence[SharedPoolEvaluation],
) -> WorkRecommendation:
    """Recommend primary and fallback pools for a work type with strict exclusion rules."""
    wt = validate_work_type(work_type)
    wt_spec = WORK_TYPE_SPECS[wt]
    affinities = WORK_AFFINITY[wt]

    excluded: list[ExcludedPoolInfo] = []
    scored_rows: list[tuple[tuple[float, float, float, str], SharedPoolEvaluation, float, float]] = []

    for pool in pool_evals:
        if (
            pool.status in INELIGIBLE_STATUSES
            or not pool.eligible
            or pool.effective_remaining_pct is None
            or pool.effective_remaining_pct <= 0.0
        ):
            excluded.append(
                ExcludedPoolInfo(
                    shared_pool_id=pool.pool_id,
                    label_ko=pool.label_ko,
                    status=pool.status,
                    status_label_ko=STATUS_LABELS_KO.get(pool.status, pool.status),
                    reason_code=pool.reason_code,
                )
            )
            continue

        quota_score = pool.effective_remaining_pct / 100.0
        affinity_score = affinities.get(pool.pool_id, 0.70)
        low_penalty = 0.25 if pool.status == HealthStatus.LOW.value else 0.0
        total_score = round(0.55 * quota_score + 0.45 * affinity_score - low_penalty, 4)

        sort_key = (
            total_score,
            pool.effective_remaining_pct,
            affinity_score,
            pool.pool_id,
        )
        scored_rows.append((sort_key, pool, affinity_score, total_score))

    scored_rows.sort(key=lambda item: item[0], reverse=True)

    candidates: list[RecommendationCandidate] = []
    for idx, (_key, pool, affinity_score, total_score) in enumerate(scored_rows, start=1):
        assert pool.effective_remaining_pct is not None
        candidates.append(
            RecommendationCandidate(
                rank=idx,
                shared_pool_id=pool.pool_id,
                label_ko=pool.label_ko,
                models_summary=pool.models_summary,
                status=pool.status,
                status_label_ko=pool.status_label_ko,
                effective_remaining_pct=pool.effective_remaining_pct,
                affinity_score=affinity_score,
                total_score=total_score,
                bottleneck_source=pool.bottleneck_source,
                bottleneck_window=pool.bottleneck_window,
                nearest_reset_at=pool.nearest_reset_at,
            )
        )

    primary = candidates[0] if candidates else None
    fallback = candidates[1] if len(candidates) >= 2 else None

    if excluded:
        excl_parts = [f"{e.shared_pool_id}({e.status_label_ko}:{e.reason_code})" for e in excluded]
        excluded_clause = f"제외된 풀 {len(excluded)}개: {', '.join(excl_parts)}."
    else:
        excluded_clause = "제외된 풀 없음."

    if primary is None:
        rationale_ko = (
            f"[{wt_spec.label_ko}] 현재 사용 가능한(정상/잔여량 주의) 공유 풀이 없어 추천할 수 없습니다. "
            f"{excluded_clause} 먼저 `collect-agy`, `collect-openclaw` 또는 수동 스냅샷(`record-manual`)으로 최신 상태를 수집하세요. "
            "실제 작업/모델 디스패치는 수행하지 않았습니다."
        )
    else:
        parts = [f"[{wt_spec.label_ko}] 1순위 권고: {_format_pool_brief(primary)}."]
        if primary.status == HealthStatus.LOW.value:
            parts.append("주의: 1순위 풀도 잔여량 주의(<15%) 상태입니다.")
        if fallback is not None:
            parts.append(f"예비(Fallback) 권고: {_format_pool_brief(fallback)}.")
        else:
            parts.append("독립적인 추가 예비(Fallback) 풀이 현재 없습니다.")
        parts.append(excluded_clause)
        parts.append("실제 작업/모델 디스패치는 수행하지 않았습니다.")
        rationale_ko = " ".join(parts)

    return WorkRecommendation(
        work_type=wt,
        work_label_ko=wt_spec.label_ko,
        dispatch_performed=False,
        primary=primary,
        fallback=fallback,
        candidates=candidates,
        excluded_pools=excluded,
        rationale_ko=rationale_ko,
    )


def recommend_all_work_types(
    pool_evals: Sequence[SharedPoolEvaluation],
) -> dict[str, WorkRecommendation]:
    """Compute advisory recommendations for every canonical work type."""
    return {
        work_type: recommend_for_work_type(work_type, pool_evals)
        for work_type in WORK_TYPE_SPECS.keys()
    }
