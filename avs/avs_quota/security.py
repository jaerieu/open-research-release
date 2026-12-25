"""Security confinement, private file permissions, and secret/log hygiene."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .models import SecurityViolationError, ValidationError

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH: Path = PROJECT_ROOT / "data" / "quota_history.sqlite3"

POOL_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL_RE = re.compile(r"(?i)(?:https?|wss?|ssh|file)://")
_SECRET_KEYWORD_RE = re.compile(
    r"(?i)\b(?:bearer|authorization|api[_-]?key|secret|password|passwd|"
    r"access[_-]?token|refresh[_-]?token|client[_-]?secret|private[_-]?key|"
    r"session[_-]?key|cookie)\b"
)
_TOKEN_PREFIX_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{10,}|"
    r"gh[pousr]_[A-Za-z0-9]{10,}|ya29\.[0-9A-Za-z_-]+|"
    r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,}|"
    r"AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]+)"
)
_OAUTH_PARAM_RE = re.compile(r"(?i)(?:code|token|key|state|signature)=[^\s&]{4,}")
_OPAQUE_LONG_ASCII_RE = re.compile(r"[A-Za-z0-9+/=_-]{28,}")


def resolve_confined_path(raw_path: str | Path) -> Path:
    """Resolve a path and enforce strict confinement inside PROJECT_ROOT."""
    if isinstance(raw_path, str) and not raw_path.strip():
        raise SecurityViolationError("경로가 비어 있습니다.")

    root_resolved = PROJECT_ROOT.resolve()
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = root_resolved / candidate

    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise SecurityViolationError(f"경로를 확인할 수 없습니다: {exc}") from exc

    if resolved == root_resolved:
        raise SecurityViolationError("프로젝트 루트 자체를 파일 경로로 사용할 수 없습니다.")
    if not resolved.is_relative_to(root_resolved):
        raise SecurityViolationError(
            "허용된 프로젝트 디렉터리(avs-quota-manager/) 밖의 경로는 사용할 수 없습니다."
        )
    return resolved


def ensure_private_directory(dir_path: Path) -> None:
    """Create a confined directory and lock its mode to 0700."""
    resolved = resolve_confined_path(dir_path)
    resolved.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(resolved, 0o700)


def harden_private_file(file_path: Path) -> None:
    """Lock a confined file (and any SQLite sidecars) to 0600."""
    resolved = resolve_confined_path(file_path)
    if resolved.exists():
        os.chmod(resolved, 0o600)
    for suffix in ("-journal", "-wal", "-shm"):
        sidecar = Path(f"{resolved}{suffix}")
        if sidecar.exists():
            os.chmod(sidecar, 0o600)


def validate_pool_id(pool_id: str) -> str:
    """Validate canonical shared_pool_id syntax."""
    if not isinstance(pool_id, str):
        raise ValidationError("공유 풀 ID는 문자열이어야 합니다.")
    normalized = pool_id.strip()
    if not POOL_ID_RE.fullmatch(normalized):
        raise ValidationError(
            "공유 풀 ID는 영문 소문자로 시작하는 3~64자의 소문자/숫자/밑줄(_)만 허용합니다."
        )
    return normalized


def validate_safe_note(note: str | None) -> str | None:
    """Validate short operational note while rejecting secrets, PII, URLs, and raw logs."""
    if note is None:
        return None
    if not isinstance(note, str):
        raise SecurityViolationError("메모(note)는 문자열이어야 합니다.")

    for ch in note:
        code = ord(ch)
        if code < 32 or code == 127:
            raise SecurityViolationError(
                "메모(note)에는 줄바꿈, 탭 또는 제어 문자를 포함할 수 없습니다."
            )

    cleaned = note.strip()
    if cleaned == "":
        return None

    if len(cleaned) > 120:
        raise SecurityViolationError("메모(note)는 120자를 초과할 수 없습니다.")

    checks = (
        (_EMAIL_RE, "이메일 주소"),
        (_URL_RE, "URL"),
        (_SECRET_KEYWORD_RE, "인증·비밀 키워드"),
        (_TOKEN_PREFIX_RE, "토큰 패턴"),
        (_OAUTH_PARAM_RE, "OAuth 쿼리 매개변수"),
        (_OPAQUE_LONG_ASCII_RE, "긴 불투명 문자열(토큰/해시 의심)"),
    )
    for pattern, label in checks:
        if pattern.search(cleaned):
            raise SecurityViolationError(
                f"보안 정책상 메모(note)에 {label}을(를) 저장할 수 없습니다."
            )
    return cleaned
