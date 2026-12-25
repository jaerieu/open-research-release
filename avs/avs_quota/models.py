"""Core data models, constants, and canonical specifications for AVS Quota Manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class QuotaManagerError(Exception):
    """Base error for AVS Quota Manager."""


class SecurityViolationError(QuotaManagerError):
    """Raised when path confinement, secret hygiene, or permission checks fail."""


class ValidationError(QuotaManagerError):
    """Raised when input values or timestamps fail validation."""


class AgyCollectionError(QuotaManagerError):
    """Base error for agy usage collection or parsing failures."""

    def __init__(self, error_code: str, message: str = "") -> None:
        self.error_code = error_code
        super().__init__(message or error_code)


class AgyParseError(AgyCollectionError):
    """Raised when agy usage output is malformed."""


class AgyExecError(AgyCollectionError):
    """Raised when agy binary resolution or invocation fails."""


class OpenClawCollectionError(QuotaManagerError):
    """Base error for openclaw usage collection or parsing failures."""

    def __init__(self, error_code: str, message: str = "") -> None:
        self.error_code = error_code
        super().__init__(message or error_code)


class OpenClawParseError(OpenClawCollectionError):
    """Raised when openclaw status --usage --json output is malformed."""


class OpenClawExecError(OpenClawCollectionError):
    """Raised when openclaw binary resolution or invocation fails."""


class HealthStatus(str, Enum):
    """Normalized health status for a window, source, or shared pool."""

    HEALTHY = "healthy"
    LOW = "low"
    EXHAUSTED = "exhausted"
    STALE = "stale"
    MALFORMED = "malformed"
    UNKNOWN = "unknown"


class WindowType(str, Enum):
    """Supported quota reset windows."""

    FIVE_HOUR = "5h"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


INELIGIBLE_STATUSES: frozenset[str] = frozenset(
    {
        HealthStatus.UNKNOWN.value,
        HealthStatus.STALE.value,
        HealthStatus.MALFORMED.value,
        HealthStatus.EXHAUSTED.value,
    }
)

STATUS_SEVERITY: dict[str, int] = {
    HealthStatus.MALFORMED.value: 5,
    HealthStatus.EXHAUSTED.value: 4,
    HealthStatus.STALE.value: 3,
    HealthStatus.UNKNOWN.value: 2,
    HealthStatus.LOW.value: 1,
    HealthStatus.HEALTHY.value: 0,
}

STATUS_LABELS_KO: dict[str, str] = {
    HealthStatus.HEALTHY.value: "정상",
    HealthStatus.LOW.value: "잔여량 주의",
    HealthStatus.EXHAUSTED.value: "소진됨",
    HealthStatus.STALE.value: "만료됨(오래됨)",
    HealthStatus.MALFORMED.value: "형식 오류",
    HealthStatus.UNKNOWN.value: "미확인",
}

WINDOW_DURATION_SECONDS: dict[str, int] = {
    WindowType.FIVE_HOUR.value: 5 * 3600,
    WindowType.DAILY.value: 24 * 3600,
    WindowType.WEEKLY.value: 7 * 86400,
    WindowType.MONTHLY.value: 31 * 86400,
}

WINDOW_LABELS_KO: dict[str, str] = {
    WindowType.FIVE_HOUR.value: "5시간 한도",
    WindowType.DAILY.value: "일간 한도",
    WindowType.WEEKLY.value: "주간 한도",
    WindowType.MONTHLY.value: "월간 한도",
}

WINDOW_ORDER: dict[str, int] = {
    WindowType.FIVE_HOUR.value: 0,
    WindowType.DAILY.value: 1,
    WindowType.WEEKLY.value: 2,
    WindowType.MONTHLY.value: 3,
}

DEFAULT_LIVE_MAX_AGE_SEC = 1800
DEFAULT_MANUAL_MAX_AGE_SEC = 10800
LOW_QUOTA_THRESHOLD_PCT = 15.0


@dataclass(frozen=True)
class SourceSpec:
    source_id: str
    origin: str
    aliases: tuple[str, ...]
    default_pool_id: str
    allowed_windows: tuple[str, ...]
    required_windows: tuple[str, ...]
    label_ko: str
    primary_surface: bool = True
    allowed_origins: tuple[str, ...] = ()


@dataclass(frozen=True)
class PoolSpec:
    pool_id: str
    label_ko: str
    models_summary: str
    default_members: tuple[str, ...]


@dataclass(frozen=True)
class WorkTypeSpec:
    work_type: str
    label_ko: str
    description_ko: str


SOURCE_SPECS: dict[str, SourceSpec] = {
    "agy_gemini": SourceSpec(
        source_id="agy_gemini",
        origin="live_agy",
        allowed_origins=("live_agy",),
        aliases=("agy_gemini", "agy-gemini"),
        default_pool_id="pool_agy_gemini",
        allowed_windows=("5h", "weekly"),
        required_windows=("5h", "weekly"),
        label_ko="Antigravity Gemini Models",
        primary_surface=True,
    ),
    "agy_claude_gpt": SourceSpec(
        source_id="agy_claude_gpt",
        origin="live_agy",
        allowed_origins=("live_agy",),
        aliases=("agy_claude_gpt", "agy-claude-gpt"),
        default_pool_id="pool_agy_claude_gpt",
        allowed_windows=("5h", "weekly"),
        required_windows=("5h", "weekly"),
        label_ko="Antigravity Claude & GPT Models",
        primary_surface=True,
    ),
    "openclaw_google": SourceSpec(
        source_id="openclaw_google",
        origin="live_openclaw",
        allowed_origins=("live_openclaw", "manual"),
        aliases=("openclaw_google", "openclaw-google"),
        default_pool_id="pool_openclaw_google",
        allowed_windows=("monthly", "weekly", "daily", "5h"),
        required_windows=(),
        label_ko="OpenClaw Google (AI Ultra)",
        primary_surface=True,
    ),
    "openclaw_openai": SourceSpec(
        source_id="openclaw_openai",
        origin="live_openclaw",
        allowed_origins=("live_openclaw",),
        aliases=("openclaw_openai", "openclaw-openai"),
        default_pool_id="pool_codex_chatgpt",
        allowed_windows=("5h", "weekly"),
        required_windows=("5h", "weekly"),
        label_ko="OpenClaw OpenAI (Codex/OAuth 공유 풀)",
        primary_surface=True,
    ),
    "codex_chatgpt": SourceSpec(
        source_id="codex_chatgpt",
        origin="manual",
        allowed_origins=("manual",),
        aliases=("codex_chatgpt", "codex-chatgpt"),
        default_pool_id="pool_codex_chatgpt",
        allowed_windows=("5h", "weekly", "daily", "monthly"),
        required_windows=(),
        label_ko="Codex / ChatGPT 통합",
        primary_surface=True,
    ),
    "codex": SourceSpec(
        source_id="codex",
        origin="manual",
        allowed_origins=("manual",),
        aliases=("codex",),
        default_pool_id="pool_codex_chatgpt",
        allowed_windows=("5h", "weekly", "daily", "monthly"),
        required_windows=(),
        label_ko="Codex CLI (OpenAI 공유 풀)",
        primary_surface=False,
    ),
    "chatgpt": SourceSpec(
        source_id="chatgpt",
        origin="manual",
        allowed_origins=("manual",),
        aliases=("chatgpt",),
        default_pool_id="pool_codex_chatgpt",
        allowed_windows=("5h", "weekly", "daily", "monthly"),
        required_windows=(),
        label_ko="ChatGPT 웹/앱 (OpenAI 공유 풀)",
        primary_surface=False,
    ),
    "gemini_app": SourceSpec(
        source_id="gemini_app",
        origin="manual",
        allowed_origins=("manual",),
        aliases=("gemini_app", "gemini-app"),
        default_pool_id="pool_gemini_app",
        allowed_windows=("daily", "weekly", "monthly", "5h"),
        required_windows=(),
        label_ko="Gemini 앱",
        primary_surface=True,
    ),
}

SOURCE_ALIAS_MAP: dict[str, str] = {
    alias: spec.source_id
    for spec in SOURCE_SPECS.values()
    for alias in spec.aliases
}

POOL_SPECS: dict[str, PoolSpec] = {
    "pool_agy_gemini": PoolSpec(
        pool_id="pool_agy_gemini",
        label_ko="Antigravity Gemini 공유 풀",
        models_summary="Gemini Neon / Carbon / Helium / Hydrogen (low–xhigh), Orchestrator (Neon/Carbon)",
        default_members=("agy_gemini",),
    ),
    "pool_agy_claude_gpt": PoolSpec(
        pool_id="pool_agy_claude_gpt",
        label_ko="Antigravity Claude·GPT 공유 풀",
        models_summary="Claude Opus 5.5 (low–high), Claude Sonnet 5.5 (low–high)",
        default_members=("agy_claude_gpt",),
    ),
    "pool_openclaw_google": PoolSpec(
        pool_id="pool_openclaw_google",
        label_ko="OpenClaw Google AI Ultra 월간 공유 풀",
        models_summary="google/gemini-4-neon, gemini-4-carbon, gemini-4-hydrogen, gemini-flash-lite-latest, gemini-3.5-flash-lite (+ OpenClaw 2026.12.16 시 gemini-helium), Gemini web_search",
        default_members=("openclaw_google",),
    ),
    "pool_codex_chatgpt": PoolSpec(
        pool_id="pool_codex_chatgpt",
        label_ko="Codex·ChatGPT OpenAI 구독 공유 풀",
        models_summary="openai/gpt-6.3-astra, gpt-6.2-astra, gpt-6-astra, gpt-6.2-sol, gpt-6.1-sol, gpt-6-sol, gpt-6.1-terra, gpt-6-luna, gpt-5.6-luna, Codex CLI, ChatGPT 웹/앱",
        default_members=("openclaw_openai", "codex_chatgpt", "codex", "chatgpt"),
    ),
    "pool_gemini_app": PoolSpec(
        pool_id="pool_gemini_app",
        label_ko="Gemini 앱 독립 한도 풀",
        models_summary="Gemini 웹/모바일 앱 대화형 세션",
        default_members=("gemini_app",),
    ),
}

WORK_TYPE_SPECS: dict[str, WorkTypeSpec] = {
    "orchestration": WorkTypeSpec(
        work_type="orchestration",
        label_ko="중앙 오케스트레이션 및 복합 설계",
        description_ko="고난도 계획 수립, 다단계 작업 조율, 아키텍처 의사결정",
    ),
    "coding": WorkTypeSpec(
        work_type="coding",
        label_ko="코드 구현·리팩터링·테스트 작성",
        description_ko="기능 구현, 버그 수정, 단위/통합 테스트 작성",
    ),
    "verification": WorkTypeSpec(
        work_type="verification",
        label_ko="독립 교차 검증·코드 리뷰·보안 감사",
        description_ko="구현 결과와 독립된 교차 검토, 회귀·경계 조건 감사",
    ),
    "research": WorkTypeSpec(
        work_type="research",
        label_ko="문서 조사·그라운딩 요약·브리핑 정리",
        description_ko="문서 분석, 검색 그라운딩, 구조화 요약",
    ),
    "lightweight": WorkTypeSpec(
        work_type="lightweight",
        label_ko="경량 유틸리티·단순 분류·상태 요약",
        description_ko="짧은 요약, 분류, 저비용 보조 작업",
    ),
}


@dataclass(frozen=True)
class ParsedQuotaMetric:
    source: str
    shared_pool_id: str
    window: str
    remaining_pct: float
    reset_at: str | None


@dataclass(frozen=True)
class AgyCollectionOutcome:
    ok: bool
    record_state: str
    error_code: str | None
    observed_at: str
    metrics: list[ParsedQuotaMetric] = field(default_factory=list)
    exit_code: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "record_state": self.record_state,
            "error_code": self.error_code,
            "observed_at_utc": self.observed_at,
            "exit_code": self.exit_code,
            "metrics": [
                {
                    "source": m.source,
                    "shared_pool_id": m.shared_pool_id,
                    "window": m.window,
                    "remaining_pct": m.remaining_pct,
                    "reset_at_utc": m.reset_at,
                }
                for m in self.metrics
            ],
        }


@dataclass(frozen=True)
class OpenClawProviderOutcome:
    provider: str
    source: str
    shared_pool_id: str
    ok: bool
    record_state: str
    error_code: str | None
    observed_at: str
    metrics: list[ParsedQuotaMetric] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "source": self.source,
            "shared_pool_id": self.shared_pool_id,
            "ok": self.ok,
            "record_state": self.record_state,
            "error_code": self.error_code,
            "observed_at_utc": self.observed_at,
            "metrics": [
                {
                    "source": m.source,
                    "shared_pool_id": m.shared_pool_id,
                    "window": m.window,
                    "remaining_pct": m.remaining_pct,
                    "reset_at_utc": m.reset_at,
                }
                for m in self.metrics
            ],
        }


@dataclass(frozen=True)
class OpenClawCollectionOutcome:
    ok: bool
    partial: bool
    record_state: str
    error_code: str | None
    evaluated_at: str
    usage_updated_at: str | None
    providers: list[OpenClawProviderOutcome] = field(default_factory=list)
    exit_code: int | None = None

    @property
    def metrics(self) -> list[ParsedQuotaMetric]:
        collected: list[ParsedQuotaMetric] = []
        for prov in self.providers:
            if prov.ok:
                collected.extend(prov.metrics)
        return collected

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "partial": self.partial,
            "record_state": self.record_state,
            "error_code": self.error_code,
            "evaluated_at_utc": self.evaluated_at,
            "usage_updated_at_utc": self.usage_updated_at,
            "exit_code": self.exit_code,
            "providers": [p.to_dict() for p in self.providers],
        }


@dataclass(frozen=True)
class ValidatedSnapshotInput:
    source: str
    shared_pool_id: str
    origin: str
    window: str
    remaining_pct: float
    observed_at: str
    reset_at: str | None
    note: str | None


@dataclass(frozen=True)
class StoredSnapshot:
    id: int
    batch_id: str
    recorded_at: str
    recorded_at_ms: int
    observed_at: str
    observed_at_ms: int
    source: str
    shared_pool_id: str
    origin: str
    window: str
    record_state: str
    remaining_pct: float | None
    reset_at: str | None
    error_code: str | None
    note: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "recorded_at_utc": self.recorded_at,
            "observed_at_utc": self.observed_at,
            "source": self.source,
            "shared_pool_id": self.shared_pool_id,
            "origin": self.origin,
            "window": self.window,
            "record_state": self.record_state,
            "remaining_pct": self.remaining_pct,
            "reset_at_utc": self.reset_at,
            "error_code": self.error_code,
            "note": self.note,
        }


@dataclass(frozen=True)
class TransitionInfo:
    has_previous: bool
    same_window: bool | None
    reset_occurred: bool
    reset_reason: str | None
    before_pct: float | None
    after_pct: float | None
    same_window_delta_pct: float | None
    before_observed_at: str | None
    before_reset_at: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "has_previous": self.has_previous,
            "same_window": self.same_window,
            "reset_occurred": self.reset_occurred,
            "reset_reason": self.reset_reason,
            "before_pct": self.before_pct,
            "after_pct": self.after_pct,
            "same_window_delta_pct": self.same_window_delta_pct,
            "before_observed_at_utc": self.before_observed_at,
            "before_reset_at_utc": self.before_reset_at,
        }


@dataclass(frozen=True)
class RecordedEntryResult:
    snapshot: StoredSnapshot
    transition: TransitionInfo

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot": self.snapshot.to_dict(),
            "transition": self.transition.to_dict(),
        }


@dataclass(frozen=True)
class WindowEvaluation:
    source: str
    window: str
    window_label_ko: str
    status: str
    status_label_ko: str
    reason_code: str
    record_state: str
    remaining_pct: float | None
    observed_at: str | None
    recorded_at: str | None
    reset_at: str | None
    age_seconds: int | None
    max_age_seconds: int
    shared_pool_id: str
    transition: TransitionInfo | None
    note: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "window": self.window,
            "window_label_ko": self.window_label_ko,
            "status": self.status,
            "status_label_ko": self.status_label_ko,
            "reason_code": self.reason_code,
            "record_state": self.record_state,
            "remaining_pct": self.remaining_pct,
            "observed_at_utc": self.observed_at,
            "recorded_at_utc": self.recorded_at,
            "reset_at_utc": self.reset_at,
            "age_seconds": self.age_seconds,
            "max_age_seconds": self.max_age_seconds,
            "shared_pool_id": self.shared_pool_id,
            "transition": self.transition.to_dict() if self.transition else None,
            "note": self.note,
        }


@dataclass(frozen=True)
class SourceEvaluation:
    source: str
    label_ko: str
    origin: str
    active_pool_id: str
    has_snapshots: bool
    status: str
    status_label_ko: str
    reason_code: str
    eligible: bool
    effective_remaining_pct: float | None
    latest_observed_at: str | None
    latest_recorded_at: str | None
    windows: list[WindowEvaluation]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "label_ko": self.label_ko,
            "origin": self.origin,
            "active_pool_id": self.active_pool_id,
            "has_snapshots": self.has_snapshots,
            "status": self.status,
            "status_label_ko": self.status_label_ko,
            "reason_code": self.reason_code,
            "eligible": self.eligible,
            "effective_remaining_pct": self.effective_remaining_pct,
            "latest_observed_at_utc": self.latest_observed_at,
            "latest_recorded_at_utc": self.latest_recorded_at,
            "windows": [w.to_dict() for w in self.windows],
        }


@dataclass(frozen=True)
class SharedPoolEvaluation:
    pool_id: str
    label_ko: str
    models_summary: str
    status: str
    status_label_ko: str
    reason_code: str
    eligible: bool
    effective_remaining_pct: float | None
    dedup_applied: bool
    member_sources: list[str]
    recorded_sources: list[str]
    unrecorded_sources: list[str]
    bottleneck_source: str | None
    bottleneck_window: str | None
    nearest_reset_at: str | None
    latest_observed_at: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "shared_pool_id": self.pool_id,
            "label_ko": self.label_ko,
            "models_summary": self.models_summary,
            "status": self.status,
            "status_label_ko": self.status_label_ko,
            "reason_code": self.reason_code,
            "eligible": self.eligible,
            "effective_remaining_pct": self.effective_remaining_pct,
            "dedup_applied": self.dedup_applied,
            "member_sources": self.member_sources,
            "recorded_sources": self.recorded_sources,
            "unrecorded_sources": self.unrecorded_sources,
            "bottleneck_source": self.bottleneck_source,
            "bottleneck_window": self.bottleneck_window,
            "nearest_reset_at_utc": self.nearest_reset_at,
            "latest_observed_at_utc": self.latest_observed_at,
        }


@dataclass(frozen=True)
class RecommendationCandidate:
    rank: int
    shared_pool_id: str
    label_ko: str
    models_summary: str
    status: str
    status_label_ko: str
    effective_remaining_pct: float
    affinity_score: float
    total_score: float
    bottleneck_source: str | None
    bottleneck_window: str | None
    nearest_reset_at: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "shared_pool_id": self.shared_pool_id,
            "label_ko": self.label_ko,
            "models_summary": self.models_summary,
            "status": self.status,
            "status_label_ko": self.status_label_ko,
            "effective_remaining_pct": self.effective_remaining_pct,
            "affinity_score": self.affinity_score,
            "total_score": self.total_score,
            "bottleneck_source": self.bottleneck_source,
            "bottleneck_window": self.bottleneck_window,
            "nearest_reset_at_utc": self.nearest_reset_at,
        }


@dataclass(frozen=True)
class ExcludedPoolInfo:
    shared_pool_id: str
    label_ko: str
    status: str
    status_label_ko: str
    reason_code: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "shared_pool_id": self.shared_pool_id,
            "label_ko": self.label_ko,
            "status": self.status,
            "status_label_ko": self.status_label_ko,
            "reason_code": self.reason_code,
        }


@dataclass(frozen=True)
class WorkRecommendation:
    work_type: str
    work_label_ko: str
    dispatch_performed: bool
    primary: RecommendationCandidate | None
    fallback: RecommendationCandidate | None
    candidates: list[RecommendationCandidate]
    excluded_pools: list[ExcludedPoolInfo]
    rationale_ko: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "work_type": self.work_type,
            "work_label_ko": self.work_label_ko,
            "dispatch_performed": self.dispatch_performed,
            "primary": self.primary.to_dict() if self.primary else None,
            "fallback": self.fallback.to_dict() if self.fallback else None,
            "candidates": [c.to_dict() for c in self.candidates],
            "excluded_pools": [e.to_dict() for e in self.excluded_pools],
            "rationale_ko": self.rationale_ko,
        }
