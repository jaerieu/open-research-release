"""Command-line interface for AVS Quota Manager v0.2."""

from __future__ import annotations

import argparse
import sys
from typing import Any, Sequence

from . import SCHEMA_VERSION, VERSION
from .agy_collector import collect_agy_usage
from .formatter import (
    build_status_payload,
    format_collect_agy_ko,
    format_collect_openclaw_ko,
    format_history_ko,
    format_recommend_ko,
    format_record_manual_ko,
    format_status_ko,
    to_pretty_json,
)
from .manual_snapshot import (
    normalize_source_name,
    parse_manual_entry_spec,
    validate_manual_snapshot_input,
)
from .models import (
    DEFAULT_LIVE_MAX_AGE_SEC,
    DEFAULT_MANUAL_MAX_AGE_SEC,
    WINDOW_DURATION_SECONDS,
    WORK_TYPE_SPECS,
    AgyCollectionOutcome,
    OpenClawCollectionOutcome,
    QuotaManagerError,
    RecordedEntryResult,
    ValidationError,
)
from .openclaw_collector import DEFAULT_OPENCLAW_TIMEOUT_SEC, collect_openclaw_usage
from .pools import evaluate_all_sources, evaluate_shared_pools
from .recommender import (
    recommend_all_work_types,
    recommend_for_work_type,
    validate_work_type,
)
from .security import DEFAULT_DB_PATH
from .storage import QuotaStorage
from .time_utils import format_iso_utc, utc_now


def _validate_positive_int(value: int, field_name: str) -> int:
    if value <= 0:
        raise ValidationError(f"{field_name}은(는) 1 이상의 정수여야 합니다.")
    return value


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="SQLite DB 경로 (프로젝트 디렉터리 내부로만 제한됨)",
    )
    common.add_argument(
        "--now",
        default=None,
        help="평가 기준 UTC 시각 오버라이드 (ISO-8601 UTC, 예: 2026-12-17T01:30:00Z)",
    )
    common.add_argument(
        "--json",
        action="store_true",
        help="기계 판독용 JSON 형식으로 출력",
    )

    parser = argparse.ArgumentParser(
        prog="avs-quota-manager",
        description="AVS Quota Manager v0.2 — 로컬 구독 쿼터 수집·이력·읽기 전용 보수적 권고 CLI (디스패치 미수행)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_collect = subparsers.add_parser(
        "collect-agy",
        parents=[common],
        help="agy usage를 읽기 전용으로 수집·파싱하고 로컬 SQLite에 저장",
    )
    p_collect.add_argument("--agy-bin", default="agy", help="agy 실행 파일 이름 또는 경로")
    p_collect.add_argument("--timeout", type=float, default=10.0, help="agy 실행 타임아웃(초, 최대 60)")
    p_collect.add_argument("--dry-run", action="store_true", help="DB에 기록하지 않고 수집 결과만 검증")

    p_openclaw = subparsers.add_parser(
        "collect-openclaw",
        parents=[common],
        help="공식 읽기 전용 `openclaw status --usage --json`으로 Google/OpenAI 사용량을 수집·정규화 저장",
    )
    p_openclaw.add_argument("--openclaw-bin", default="openclaw", help="openclaw 실행 파일 이름 또는 경로")
    p_openclaw.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_OPENCLAW_TIMEOUT_SEC,
        help="openclaw 실행 타임아웃(초, 기본 60, 최대 60)",
    )
    p_openclaw.add_argument(
        "--live-max-age-sec",
        type=int,
        default=DEFAULT_LIVE_MAX_AGE_SEC,
        help=f"openclaw usage.updatedAt 신선도 기준(초, 기본 {DEFAULT_LIVE_MAX_AGE_SEC})",
    )
    p_openclaw.add_argument("--dry-run", action="store_true", help="DB에 기록하지 않고 수집·파싱 결과만 검증")

    p_manual = subparsers.add_parser(
        "record-manual",
        parents=[common],
        help="OpenClaw Google / Codex·ChatGPT / Gemini 앱 수동 스냅샷 기록",
    )
    p_manual.add_argument(
        "--source",
        required=True,
        help="수동 소스 (openclaw_google, codex_chatgpt, codex, chatgpt, gemini_app)",
    )
    p_manual.add_argument("--window", default=None, help="한도 창 (5h, daily, weekly, monthly)")
    p_manual.add_argument("--remaining", default=None, help="잔여 비율 (0~100 또는 '69%%')")
    p_manual.add_argument("--reset-at", default=None, help="선택적 리셋 예정 UTC 시각 (ISO-8601 UTC)")
    p_manual.add_argument(
        "--entry",
        action="append",
        default=[],
        help="다중 창 입력 (WIN=PCT 또는 WIN=PCT@ISO_UTC, 반복 가능)",
    )
    p_manual.add_argument("--observed-at", default=None, help="관측 UTC 시각 (생략 시 현재 UTC)")
    p_manual.add_argument("--shared-pool", default=None, help="선택적 공유 풀 ID 재정의")
    p_manual.add_argument("--note", default=None, help="짧은 운영 메모 (비밀·이메일·URL·로그 금지)")

    p_status = subparsers.add_parser(
        "status",
        parents=[common],
        help="전체 소스, 공유 풀 중복제거 상태 및 작업별 권고 조회",
    )
    p_status.add_argument("--collect-agy", action="store_true", help="조회 전 agy usage 자동 수집 수행")
    p_status.add_argument("--agy-bin", default="agy", help="agy 실행 파일 이름 또는 경로")
    p_status.add_argument("--timeout", type=float, default=10.0, help="agy 실행 타임아웃(초)")
    p_status.add_argument("--collect-openclaw", action="store_true", help="조회 전 openclaw 사용량 자동 수집 수행")
    p_status.add_argument("--openclaw-bin", default="openclaw", help="openclaw 실행 파일 이름 또는 경로")
    p_status.add_argument(
        "--openclaw-timeout",
        type=float,
        default=DEFAULT_OPENCLAW_TIMEOUT_SEC,
        help="openclaw 실행 타임아웃(초, 기본 60, 최대 60)",
    )
    p_status.add_argument(
        "--live-max-age-sec",
        type=int,
        default=DEFAULT_LIVE_MAX_AGE_SEC,
        help=f"실시간 agy/openclaw 스냅샷 신선도 기준(초, 기본 {DEFAULT_LIVE_MAX_AGE_SEC})",
    )
    p_status.add_argument(
        "--manual-max-age-sec",
        type=int,
        default=DEFAULT_MANUAL_MAX_AGE_SEC,
        help=f"수동 스냅샷 신선도 기준(초, 기본 {DEFAULT_MANUAL_MAX_AGE_SEC})",
    )
    p_status.add_argument(
        "--work-type",
        default=None,
        help=f"특정 작업 유형만 권고 표시 ({', '.join(WORK_TYPE_SPECS.keys())})",
    )

    p_rec = subparsers.add_parser(
        "recommend",
        parents=[common],
        help="로컬 DB 읽기 전용 조회 기반 작업 유형별 최적/예비 모델 풀 권고 (외부 호출·디스패치 미수행)",
    )
    p_rec.add_argument(
        "--work-type",
        default=None,
        help=f"특정 작업 유형 지정 ({', '.join(WORK_TYPE_SPECS.keys())}; 생략 시 전체)",
    )
    p_rec.add_argument(
        "--live-max-age-sec",
        type=int,
        default=DEFAULT_LIVE_MAX_AGE_SEC,
        help=f"실시간 agy/openclaw 스냅샷 신선도 기준(초, 기본 {DEFAULT_LIVE_MAX_AGE_SEC})",
    )
    p_rec.add_argument(
        "--manual-max-age-sec",
        type=int,
        default=DEFAULT_MANUAL_MAX_AGE_SEC,
        help=f"수동 스냅샷 신선도 기준(초, 기본 {DEFAULT_MANUAL_MAX_AGE_SEC})",
    )

    p_hist = subparsers.add_parser(
        "history",
        parents=[common],
        help="로컬 SQLite에 저장된 스냅샷 이력 조회",
    )
    p_hist.add_argument("--source", default=None, help="필터링할 소스")
    p_hist.add_argument("--window", default=None, help="필터링할 한도 창 (5h, daily, weekly, monthly)")
    p_hist.add_argument("--limit", type=int, default=20, help="조회 건수 (1~500, 기본 20)")

    return parser


def _handle_collect_agy(args: argparse.Namespace) -> int:
    raise ValidationError("offline-only public release: collect-agy is disabled")
    now_dt = utc_now(args.now)
    outcome = collect_agy_usage(
        agy_bin=args.agy_bin,
        timeout_sec=args.timeout,
        now_dt=now_dt,
    )
    recorded: list[RecordedEntryResult] = []
    if not args.dry_run:
        storage = QuotaStorage(args.db)
        recorded = storage.record_agy_outcome(outcome, recorded_now=now_dt)

    if args.json:
        payload: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "tool": "avs-quota-manager",
            "version": VERSION,
            "command": "collect-agy",
            "dry_run": bool(args.dry_run),
            "dispatch_performed": False,
            "agy_collection": outcome.to_dict(),
            "recorded": [r.to_dict() for r in recorded],
        }
        print(to_pretty_json(payload))
    else:
        print(format_collect_agy_ko(outcome, recorded, dry_run=bool(args.dry_run)))

    return 0 if outcome.ok else 2


def _handle_collect_openclaw(args: argparse.Namespace) -> int:
    raise ValidationError("offline-only public release: collect-openclaw is disabled")
    now_dt = utc_now(args.now) if args.now is not None else None
    live_max = _validate_positive_int(args.live_max_age_sec, "--live-max-age-sec")
    outcome = collect_openclaw_usage(
        openclaw_bin=args.openclaw_bin,
        timeout_sec=args.timeout,
        max_age_sec=live_max,
        now_dt=now_dt,
    )
    recorded: list[RecordedEntryResult] = []
    if not args.dry_run:
        storage = QuotaStorage(args.db)
        rec_dt = now_dt if now_dt is not None else utc_now()
        recorded = storage.record_openclaw_outcome(outcome, recorded_now=rec_dt)

    if args.json:
        payload: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "tool": "avs-quota-manager",
            "version": VERSION,
            "command": "collect-openclaw",
            "dry_run": bool(args.dry_run),
            "dispatch_performed": False,
            "openclaw_collection": outcome.to_dict(),
            "recorded": [r.to_dict() for r in recorded],
        }
        print(to_pretty_json(payload))
    else:
        print(format_collect_openclaw_ko(outcome, recorded, dry_run=bool(args.dry_run)))

    return 0 if outcome.ok else 2


def _handle_record_manual(args: argparse.Namespace) -> int:
    now_dt = utc_now(args.now)
    entries: list[tuple[str, Any, str | None]] = []

    if args.window is not None or args.remaining is not None:
        if args.window is None or args.remaining is None:
            raise ValidationError("--window와 --remaining은 반드시 함께 지정해야 합니다.")
        entries.append((args.window, args.remaining, args.reset_at))
    elif args.reset_at is not None:
        raise ValidationError("--reset-at은 --window 및 --remaining과 함께 지정해야 합니다.")

    for raw_entry in args.entry:
        entries.append(parse_manual_entry_spec(raw_entry))

    validated = validate_manual_snapshot_input(
        source_raw=args.source,
        entries=entries,
        observed_at_raw=args.observed_at,
        shared_pool_raw=args.shared_pool,
        note_raw=args.note,
        now_dt=now_dt,
    )
    storage = QuotaStorage(args.db)
    recorded = storage.record_manual_snapshots(validated, recorded_now=now_dt)

    if args.json:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "tool": "avs-quota-manager",
            "version": VERSION,
            "command": "record-manual",
            "recorded_at_utc": format_iso_utc(now_dt),
            "dispatch_performed": False,
            "recorded": [r.to_dict() for r in recorded],
        }
        print(to_pretty_json(payload))
    else:
        print(format_record_manual_ko(recorded))
    return 0


def _handle_status_or_recommend(args: argparse.Namespace, recommend_only: bool) -> int:
    now_dt = utc_now(args.now) if args.now is not None else None
    live_max = _validate_positive_int(args.live_max_age_sec, "--live-max-age-sec")
    manual_max = _validate_positive_int(args.manual_max_age_sec, "--manual-max-age-sec")
    target_wt = validate_work_type(args.work_type) if args.work_type is not None else None

    agy_outcome: AgyCollectionOutcome | None = None
    collect_transitions: list[RecordedEntryResult] | None = None
    openclaw_outcome: OpenClawCollectionOutcome | None = None
    openclaw_transitions: list[RecordedEntryResult] | None = None

    if recommend_only:
        # Strictly read-only DB recommendation: zero external subprocess calls, zero writes.
        storage = QuotaStorage(args.db, read_only=True)
        eval_dt = now_dt if now_dt is not None else utc_now()
    else:
        if args.collect_agy or args.collect_openclaw:
            raise ValidationError("offline-only public release: status --collect-* flags are disabled")
        will_write = False
        storage = QuotaStorage(args.db, read_only=not will_write)
        if args.collect_agy:
            agy_now = now_dt if now_dt is not None else utc_now()
            agy_outcome = collect_agy_usage(
                agy_bin=args.agy_bin,
                timeout_sec=args.timeout,
                now_dt=agy_now,
            )
            collect_transitions = storage.record_agy_outcome(agy_outcome, recorded_now=agy_now)
        if args.collect_openclaw:
            openclaw_outcome = collect_openclaw_usage(
                openclaw_bin=args.openclaw_bin,
                timeout_sec=args.openclaw_timeout,
                max_age_sec=live_max,
                now_dt=now_dt,
            )
            oc_rec_dt = now_dt if now_dt is not None else utc_now()
            openclaw_transitions = storage.record_openclaw_outcome(
                openclaw_outcome,
                recorded_now=oc_rec_dt,
            )
        eval_dt = now_dt if now_dt is not None else utc_now()

    latest = storage.get_latest_by_source_window()
    source_evals = evaluate_all_sources(
        latest,
        now_dt=eval_dt,
        live_max_age_sec=live_max,
        manual_max_age_sec=manual_max,
    )
    pool_evals = evaluate_shared_pools(source_evals)

    if target_wt is not None:
        recommendations = {target_wt: recommend_for_work_type(target_wt, pool_evals)}
    else:
        recommendations = recommend_all_work_types(pool_evals)

    if args.json:
        payload = build_status_payload(
            now_dt=eval_dt,
            source_evals=source_evals,
            pool_evals=pool_evals,
            recommendations=recommendations,
            live_max_age_sec=live_max,
            manual_max_age_sec=manual_max,
            agy_outcome=agy_outcome,
            collect_transitions=collect_transitions,
            openclaw_outcome=openclaw_outcome,
            openclaw_transitions=openclaw_transitions,
        )
        if recommend_only:
            payload = {
                "schema_version": SCHEMA_VERSION,
                "tool": "avs-quota-manager",
                "version": VERSION,
                "command": "recommend",
                "read_only": True,
                "external_calls_performed": False,
                "evaluated_at_utc": format_iso_utc(eval_dt),
                "dispatch_performed": False,
                "policy": payload["policy"],
                "shared_pools": payload["shared_pools"],
                "recommendations": payload["recommendations"],
            }
        print(to_pretty_json(payload))
    else:
        if recommend_only:
            print(format_recommend_ko(eval_dt, recommendations))
        else:
            print(
                format_status_ko(
                    eval_dt,
                    source_evals,
                    pool_evals,
                    recommendations,
                    agy_outcome=agy_outcome,
                    openclaw_outcome=openclaw_outcome,
                )
            )
    return 0


def _handle_history(args: argparse.Namespace) -> int:
    source_filter = normalize_source_name(args.source) if args.source is not None else None
    window_filter: str | None = None
    if args.window is not None:
        window_filter = args.window.strip().lower()
        if window_filter not in WINDOW_DURATION_SECONDS:
            allowed = ", ".join(WINDOW_DURATION_SECONDS.keys())
            raise ValidationError(f"지원하지 않는 한도 창 '{args.window}'입니다. (허용: {allowed})")

    storage = QuotaStorage(args.db, read_only=True)
    snapshots = storage.get_history(
        source=source_filter,
        window=window_filter,
        limit=args.limit,
    )
    if args.json:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "tool": "avs-quota-manager",
            "version": VERSION,
            "command": "history",
            "dispatch_performed": False,
            "count": len(snapshots),
            "history": [s.to_dict() for s in snapshots],
        }
        print(to_pretty_json(payload))
    else:
        print(format_history_ko(snapshots))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    want_json = bool(getattr(args, "json", False))

    try:
        if args.command == "collect-agy":
            return _handle_collect_agy(args)
        if args.command == "collect-openclaw":
            return _handle_collect_openclaw(args)
        if args.command == "record-manual":
            return _handle_record_manual(args)
        if args.command == "status":
            return _handle_status_or_recommend(args, recommend_only=False)
        if args.command == "recommend":
            return _handle_status_or_recommend(args, recommend_only=True)
        if args.command == "history":
            return _handle_history(args)
        raise ValidationError(f"알 수 없는 명령입니다: {args.command}")
    except QuotaManagerError as exc:
        if want_json:
            err_payload = {
                "ok": False,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "dispatch_performed": False,
            }
            print(to_pretty_json(err_payload), file=sys.stderr)
        else:
            print(f"오류: {exc}", file=sys.stderr)
        return 2
