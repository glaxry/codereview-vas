"""Local control-plane authentication, RBAC, rate limiting, and Webhook HMAC."""

import hashlib
import hmac
import threading
import time
from dataclasses import dataclass, field

from codereview_mas_contracts.ids import TenantId


@dataclass(frozen=True)
class ApiPrincipal:
    subject: str
    tenant_id: TenantId | None
    roles: frozenset[str]


@dataclass(frozen=True)
class ApiSecurityConfig:
    bearer_tokens: tuple[tuple[str, ApiPrincipal], ...]
    webhook_secret: bytes
    requests_per_minute: int = 120

    @classmethod
    def local_test(cls) -> ApiSecurityConfig:
        return cls(
            bearer_tokens=(
                (
                    "phase1-local-test-token",
                    ApiPrincipal(
                        subject="phase1-local-test",
                        tenant_id=None,
                        roles=frozenset({"review:read", "review:write", "artifact:read"}),
                    ),
                ),
            ),
            webhook_secret=b"phase1-local-webhook-secret",
        )


@dataclass
class FixedWindowRateLimiter:
    limit: int
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _windows: dict[str, tuple[int, int]] = field(default_factory=dict)

    def allow(self, subject: str) -> bool:
        window = int(time.monotonic() // 60)
        with self._lock:
            current_window, count = self._windows.get(subject, (window, 0))
            if current_window != window:
                current_window, count = window, 0
            if count >= self.limit:
                return False
            self._windows[subject] = (current_window, count + 1)
            return True


def authenticate(config: ApiSecurityConfig, token: str) -> ApiPrincipal | None:
    for expected, principal in config.bearer_tokens:
        if hmac.compare_digest(token, expected):
            return principal
    return None


def verify_webhook(config: ApiSecurityConfig, body: bytes, signature: str) -> bool:
    expected = "sha256=" + hmac.new(config.webhook_secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def subject_hash(subject: str) -> str:
    return "sha256:" + hashlib.sha256(subject.encode()).hexdigest()
