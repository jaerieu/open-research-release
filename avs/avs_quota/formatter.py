"""Korean human-readable formatting and machine-readable JSON payload builders."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Sequence

from . import SCHEMA_VERSION, VERSION
from .models import (
    INELIGIBLE_STATUSES,
    LOW_QUOTA_THRESHOLD_PCT,
    SOURCE_SPECS,
    WINDOW_LABELS_KO,
    AgyCollectionOutcome,
    OpenClawCollectionOutcome,
    RecordedEntryResult,
    SharedPoolEvaluation,
    SourceEvaluation,
    StoredSnapshot,
    TransitionInfo,
    WorkRecommendation,
)
from .time_utils import format_iso_utc

_RESET_REASON_KO: dict[str, str] = {
    "passed_previous_reset_at": "이전 리셋 시각 경과",
    "reset_schedule_advanced": "다음 리셋 일정 갱신",
    "reset_to_full_unscheduled": "미지정 리셋 후 100% 복구",
    "window_duration_elapsed": "한도 주기 경과",
    "quota_replenished": "잔여량 회복 증가",
}

_REASON_CODE_KO: dict[str, str] = {
    "ok": "정상",
    "low_remaining_quota": "잔여량 15% 미만 주의",
    "quota_zero": "잔여량 0% 소진",
    "ttl_expired": "관측 유효시간(TTL) 만료",
    "reset_window_passed": "리셋 예정 시각 경과 후 미갱신",
    "no_snapshot": "기록된 스냅샷 없음",
    "no_pool_snapshots": "풀에 기록된 스냅샷 없음",
    "missing_required_window": "필수 한도 창 누락",
    "future_timestamp": "미래 시각 이상치",
    "db_row_corrupted": "저장소 행 손상",
    "agy_timeout": "agy usage 시간 초과",
    "agy_not_found": "agy 실행 파일 미발견",
    "agy_exec_oserror": "agy 실행 오류",
    "agy_nonzero_exit": "agy 비정상 종료",
    "agy_empty_output": "agy 빈 출력",
    "agy_invalid_columns": "agy 열 형식 오류",
    "agy_unknown_group": "agy 알 수 없는 모델 그룹",
    "agy_unknown_window": "agy 알 수 없는 한도 창",
    "agy_duplicate_row": "agy 중복 행",
    "agy_invalid_percentage": "agy 백분율 형식 오류",
    "agy_invalid_reset_utc": "agy 리셋 UTC 시각 오류",
    "agy_missing_expected_rows": "agy 필수 행 누락",
    "openclaw_timeout": "openclaw status --usage --json 시간 초과",
    "openclaw_not_found": "openclaw 실행 파일 미발견",
    "openclaw_exec_oserror": "openclaw 실행 오류",
    "openclaw_nonzero_exit": "openclaw 비정상 종료",
    "openclaw_empty_output": "openclaw 빈 출력",
    "openclaw_invalid_json": "openclaw JSON 파싱 오류",
    "openclaw_missing_usage": "openclaw usage 객체 누락",
    "openclaw_invalid_updated_at": "openclaw updatedAt 타임스탬프 오류",
    "openclaw_future_updated_at": "openclaw 미래 updatedAt 이상치",
    "openclaw_stale_updated_at": "openclaw updatedAt 신선도 만료",
    "openclaw_invalid_providers": "openclaw providers 배열 형식 오류",
    "openclaw_invalid_provider_entry": "openclaw provider 항목 형식 오류",
    "openclaw_missing_provider": "openclaw 대상 공급자 미응답",
    "openclaw_duplicate_provider": "openclaw 중복 공급자 항목",
    "openclaw_provider_error": "openclaw 공급자 오류 보고",
    "openclaw_missing_windows": "openclaw 한도 창 누락",
    "openclaw_invalid_window_entry": "openclaw 한도 창 항목 형식 오류",
    "openclaw_unknown_window": "openclaw 알 수 없는 한도 창 라벨",
    "openclaw_duplicate_window": "openclaw 중복 한도 창",
    "openclaw_invalid_used_percent": "openclaw usedPercent 형식 오류",
    "openclaw_out_of_range_percent": "openclaw usedPercent 범위(0~100) 이탈",
    "openclaw_invalid_reset_at": "openclaw resetAt 타임스탬프 오류",
    "openclaw_reset_window_passed": "openclaw resetAt 이미 경과",
    "openclaw_missing_expected_window": "openclaw 필수 한도 창 누락",
    "openclaw_collection_failed": "openclaw 수집 실패",
}


def reason_to_ko(code: str | None) -> str:
    if not code:
        return "-"
    return _REASON_CODE_KO.get(code, code)


def format_transition_ko(trans: TransitionInfo | None) -> str:
    if trans is None or not trans.has_previous:
        return "이전 비교 기록 없음 (초기 측정)"
    before_s = f"{trans.before_pct:g}%" if trans.before_pct is not None else "없음"
    after_s = f"{trans.after_pct:g}%" if trans.after_pct is not None else "없음"
    if trans.reset_occurred:
        r_ko = _RESET_REASON_KO.get(trans.reset_reason or "", trans.reset_reason or "리셋")
        return f"[리셋 감지: {r_ko}] 이전 {before_s} -> 리셋 후 {after_s}"
    if trans.same_window and trans.same_window_delta_pct is not None:
        sign = "+" if trans.same_window_delta_pct > 0 else ""
        return f"동일 창 변화: {before_s} -> {after_s} ({sign}{trans.same_window_delta_pct:g}%p)"
    return f"이전 {before_s} -> 현재 {after_s}"


def format_age_ko(age_seconds: int | None) -> str:
    if age_seconds is None:
        return "-"
    if age_seconds < 0:
        return f"미래({abs(age_seconds)}초)"
    if age_seconds < 60:
        return f"{age_seconds}초 전"
    if age_seconds < 3600:
        return f"{age_seconds // 60}분 {age_seconds % 60}초 전"
    hours = age_seconds // 3600
    mins = (age_seconds % 3600) // 60
    return f"{hours}시간 {mins}분 전"


def to_pretty_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_status_payload(
    now_dt: datetime,
    source_evals: Sequence[SourceEvaluation],
    pool_evals: Sequence[SharedPoolEvaluation],
    recommendations: dict[str, WorkRecommendation],
    live_max_age_sec: int,
    manual_max_age_sec: int,
    agy_outcome: AgyCollectionOutcome | None = None,
    collect_transitions: Sequence[RecordedEntryResult] | None = None,
    openclaw_outcome: OpenClawCollectionOutcome | None = None,
    openclaw_transitions: Sequence[RecordedEntryResult] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "tool": "avs-quota-manager",
        "version": VERSION,
        "evaluated_at_utc": format_iso_utc(now_dt),
        "dispatch_performed": False,
        "policy": {
            "live_max_age_seconds": live_max_age_sec,
            "manual_max_age_seconds": manual_max_age_sec,
            "low_quota_threshold_pct": LOW_QUOTA_THRESHOLD_PCT,
            "excluded_statuses": sorted(INELIGIBLE_STATUSES),
        },
        "sources": [s.to_dict() for s in source_evals],
        "shared_pools": [p.to_dict() for p in pool_evals],
        "recommendations": {wt: rec.to_dict() for wt, rec in recommendations.items()},
    }
    if agy_outcome is not None:
        payload["agy_collection"] = {
            **agy_outcome.to_dict(),
            "recorded": [r.to_dict() for r in (collect_transitions or [])],
        }
    if openclaw_outcome is not None:
        payload["openclaw_collection"] = {
            **openclaw_outcome.to_dict(),
            "recorded": [r.to_dict() for r in (openclaw_transitions or [])],
        }
    return payload


def format_collect_agy_ko(
    outcome: AgyCollectionOutcome,
    recorded: Sequence[RecordedEntryResult],
    dry_run: bool,
) -> str:
    lines = [
        f"[AVS Quota Manager v{VERSION}] agy usage 수집 결과",
        f"- 관측 시각(UTC): {outcome.observed_at}",
        f"- 실행 모드: {'드라이런(저장 안 함)' if dry_run else '로컬 SQLite 저장 완료'}",
        f"- 디스패치 여부: 미수행 (dispatch_performed=false)",
    ]
    if not outcome.ok:
        lines.append(
            f"- 수집 실패(안전 차단): 상태={outcome.record_state}, 코드={outcome.error_code} ({reason_to_ko(outcome.error_code)})"
        )
        if outcome.exit_code is not None:
            lines.append(f"- 종료 코드: {outcome.exit_code} (원시 로그는 저장·출력하지 않음)")
        return "\n".join(lines)

    lines.append("- 수집된 항목:")
    if recorded:
        for item in recorded:
            s = item.snapshot
            win_ko = WINDOW_LABELS_KO.get(s.window, s.window)
            reset_s = s.reset_at or "미제공"
            lines.append(
                f"  * {s.source} / {win_ko}: {s.remaining_pct:g}% | 리셋={reset_s} | {format_transition_ko(item.transition)}"
            )
    else:
        for m in outcome.metrics:
            win_ko = WINDOW_LABELS_KO.get(m.window, m.window)
            reset_s = m.reset_at or "미제공"
            lines.append(f"  * {m.source} / {win_ko}: {m.remaining_pct:g}% | 리셋={reset_s}")
    return "\n".join(lines)


def format_collect_openclaw_ko(
    outcome: OpenClawCollectionOutcome,
    recorded: Sequence[RecordedEntryResult],
    dry_run: bool,
) -> str:
    lines = [
        f"[AVS Quota Manager v{VERSION}] openclaw status --usage --json 수집 결과",
        f"- 평가 시각(UTC): {outcome.evaluated_at}",
        f"- usage.updatedAt(UTC): {outcome.usage_updated_at or '미제공'}",
        f"- 실행 모드: {'드라이런(저장 안 함)' if dry_run else '로컬 SQLite 저장 완료'}",
        "- 디스패치 여부: 미수행 (dispatch_performed=false)",
        "- 개인정보 보호: 원시 응답·STDERR·계정/프로필 식별자는 저장·출력하지 않음",
    ]
    if outcome.exit_code is not None and not outcome.ok:
        lines.append(f"- 종료 코드: {outcome.exit_code}")

    recorded_by_key: dict[tuple[str, str], RecordedEntryResult] = {
        (item.snapshot.source, item.snapshot.window): item for item in recorded
    }
    for prov in outcome.providers:
        if prov.ok:
            lines.append(f"- 공급자 {prov.provider} ({prov.source}): 정상 수집")
            for m in prov.metrics:
                win_ko = WINDOW_LABELS_KO.get(m.window, m.window)
                reset_s = m.reset_at or "미제공"
                rec_item = recorded_by_key.get((m.source, m.window))
                trans_s = f" | {format_transition_ko(rec_item.transition)}" if rec_item else ""
                lines.append(f"  * {m.source} / {win_ko}: {m.remaining_pct:g}% | 리셋={reset_s}{trans_s}")
        else:
            lines.append(
                f"- 공급자 {prov.provider} ({prov.source}): 실패 격리(안전 차단) | "
                f"상태={prov.record_state}, 코드={prov.error_code} ({reason_to_ko(prov.error_code)})"
            )
    return "\n".join(lines)


def format_record_manual_ko(recorded: Sequence[RecordedEntryResult]) -> str:
    lines = [
        f"[AVS Quota Manager v{VERSION}] 수동 쿼터 스냅샷 기록 완료",
        "- 디스패치 여부: 미수행 (dispatch_performed=false)",
    ]
    for item in recorded:
        s = item.snapshot
        win_ko = WINDOW_LABELS_KO.get(s.window, s.window)
        reset_s = s.reset_at or "미제공"
        note_s = s.note or "-"
        lines.append(
            f"  * {s.source} ({s.shared_pool_id}) / {win_ko}: {s.remaining_pct:g}% "
            f"| 관측={s.observed_at} | 리셋={reset_s} | 메모={note_s}"
        )
        lines.append(f"    -> {format_transition_ko(item.transition)}")
    return "\n".join(lines)


def format_status_ko(
    now_dt: datetime,
    source_evals: Sequence[SourceEvaluation],
    pool_evals: Sequence[SharedPoolEvaluation],
    recommendations: dict[str, WorkRecommendation],
    agy_outcome: AgyCollectionOutcome | None = None,
    openclaw_outcome: OpenClawCollectionOutcome | None = None,
) -> str:
    lines = [
        f"=== AVS Quota Manager v{VERSION} 상태 요약 ===",
        f"평가 시각(UTC): {format_iso_utc(now_dt)}",
        "권고 전용 모드: 실제 모델/작업 디스패치는 수행하지 않습니다 (dispatch_performed=false).",
    ]
    if agy_outcome is not None and not agy_outcome.ok:
        lines.append(
            f"[경고] 최신 agy usage 수집 실패({agy_outcome.error_code}: {reason_to_ko(agy_outcome.error_code)}) "
            "-> 해당 풀은 추천에서 제외되었습니다."
        )
    if openclaw_outcome is not None and not openclaw_outcome.ok:
        failed_provs = [
            f"{p.source}({p.error_code}:{reason_to_ko(p.error_code)})"
            for p in openclaw_outcome.providers
            if not p.ok
        ]
        lines.append(
            f"[경고] 최신 openclaw 수집 부분/전체 실패({', '.join(failed_provs)}) "
            "-> 실패한 공급자 풀은 보수적으로 추천에서 제외되었습니다."
        )

    lines.append("")
    lines.append("[1] 소스별 관측 상태")
    for src in source_evals:
        eff = f"{src.effective_remaining_pct:g}%" if src.effective_remaining_pct is not None else "-"
        lines.append(
            f"- {src.label_ko} ({src.source}, 풀={src.active_pool_id}): "
            f"{src.status_label_ko} [{src.status}] | 실효 잔여={eff} | 사유={reason_to_ko(src.reason_code)}"
        )
        if not src.windows:
            lines.append("  * 기록된 스냅샷 없음")
            continue
        for w in src.windows:
            pct_s = f"{w.remaining_pct:g}%" if w.remaining_pct is not None else "-"
            reset_s = w.reset_at or "미제공"
            lines.append(
                f"  * {w.window_label_ko}({w.window}): {w.status_label_ko} ({pct_s}) | "
                f"관측={w.observed_at} ({format_age_ko(w.age_seconds)}) | 리셋={reset_s}"
            )
            if w.transition is not None:
                lines.append(f"    변화: {format_transition_ko(w.transition)}")

    lines.append("")
    lines.append("[2] 공유 풀 보수적 중복제거 요약 (최악 상태·최소 잔여량 기준)")
    for pool in pool_evals:
        eff = f"{pool.effective_remaining_pct:g}%" if pool.effective_remaining_pct is not None else "-"
        dedup_tag = "중복제거 적용" if pool.dedup_applied else "단일/기준 풀"
        elig_tag = "추천 가능" if pool.eligible else "추천 제외"
        recorded_s = ", ".join(pool.recorded_sources) if pool.recorded_sources else "없음"
        lines.append(
            f"- {pool.label_ko} ({pool.pool_id}): {pool.status_label_ko} | "
            f"실효 잔여={eff} | {elig_tag} | {dedup_tag} (기록 소스: {recorded_s})"
        )
        lines.append(f"  모델: {pool.models_summary}")
        if pool.bottleneck_source and pool.bottleneck_window:
            lines.append(
                f"  병목: {pool.bottleneck_source}/{pool.bottleneck_window} | "
                f"최근 리셋={pool.nearest_reset_at or '미제공'} | 사유={reason_to_ko(pool.reason_code)}"
            )

    lines.append("")
    lines.append("[3] 작업 유형별 모델 풀 권고 (초기화/만료/형식오류/소진 풀 자동 제외)")
    for rec in recommendations.values():
        p_txt = (
            f"{rec.primary.shared_pool_id} ({rec.primary.effective_remaining_pct:g}%)"
            if rec.primary
            else "없음"
        )
        f_txt = (
            f"{rec.fallback.shared_pool_id} ({rec.fallback.effective_remaining_pct:g}%)"
            if rec.fallback
            else "없음"
        )
        lines.append(f"- {rec.work_label_ko} ({rec.work_type}): 1순위={p_txt} | 예비={f_txt}")
        lines.append(f"  근거: {rec.rationale_ko}")

    return "\n".join(lines)


def format_recommend_ko(
    now_dt: datetime,
    recommendations: dict[str, WorkRecommendation],
) -> str:
    lines = [
        f"=== AVS Quota Manager v{VERSION} 작업별 풀 권고 ===",
        f"평가 시각(UTC): {format_iso_utc(now_dt)}",
        "권고 전용 모드: 실제 모델/작업 디스패치는 수행하지 않습니다 (dispatch_performed=false).",
    ]
    for rec in recommendations.values():
        lines.append("")
        lines.append(f"[{rec.work_label_ko} ({rec.work_type})]")
        if rec.primary:
            lines.append(
                f"- 1순위: {rec.primary.label_ko} ({rec.primary.shared_pool_id}) "
                f"| 실효 잔여 {rec.primary.effective_remaining_pct:g}% | 총점 {rec.primary.total_score:.3f}"
            )
            lines.append(f"  대상 모델: {rec.primary.models_summary}")
        else:
            lines.append("- 1순위: 없음 (사용 가능한 풀 없음)")

        if rec.fallback:
            lines.append(
                f"- 예비(Fallback): {rec.fallback.label_ko} ({rec.fallback.shared_pool_id}) "
                f"| 실효 잔여 {rec.fallback.effective_remaining_pct:g}% | 총점 {rec.fallback.total_score:.3f}"
            )
        else:
            lines.append("- 예비(Fallback): 없음")

        if rec.excluded_pools:
            excl_s = ", ".join(f"{e.shared_pool_id}({e.status_label_ko})" for e in rec.excluded_pools)
            lines.append(f"- 제외됨: {excl_s}")
        lines.append(f"- 판단 근거: {rec.rationale_ko}")
    return "\n".join(lines)


def format_history_ko(snapshots: Sequence[StoredSnapshot]) -> str:
    lines = [
        f"=== AVS Quota Manager v{VERSION} 저장 이력 ({len(snapshots)}건) ===",
        "원시 시크릿·전체 CLI 로그는 저장하지 않습니다.",
    ]
    if not snapshots:
        lines.append("- 저장된 스냅샷 이력이 없습니다.")
        return "\n".join(lines)

    for s in snapshots:
        pct_s = f"{s.remaining_pct:g}%" if s.remaining_pct is not None else "-"
        src_label = SOURCE_SPECS[s.source].label_ko if s.source in SOURCE_SPECS else s.source
        extra = f" 오류={s.error_code}" if s.error_code else ""
        note_s = f" 메모={s.note}" if s.note else ""
        lines.append(
            f"- #{s.id} | 관측={s.observed_at} | 기록={s.recorded_at} | "
            f"{src_label} ({s.source}/{s.window}) | 상태={s.record_state} | "
            f"잔여={pct_s} | 리셋={s.reset_at or '미제공'} | 풀={s.shared_pool_id}{extra}{note_s}"
        )
    return "\n".join(lines)
