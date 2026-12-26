from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from fastapi import status
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.errors import build_error_response


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class InMemoryRateLimiter:
    """Thread-safe sliding-window per-key rate limiter with stale-bucket eviction."""

    def __init__(
        self,
        max_requests: int = 60,
        window_seconds: int = 60,
        clock: Callable[[], float] | None = None,
        max_buckets: int = 10_000,
    ) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        if max_buckets <= 0:
            raise ValueError("max_buckets must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_buckets = max_buckets
        self._clock = clock or time.monotonic
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._checks_since_evict = 0

    def _evict_expired_locked(self, cutoff: float) -> None:
        stale_keys = [
            key
            for key, bucket in self._buckets.items()
            if not bucket or bucket[-1] <= cutoff
        ]
        for key in stale_keys:
            del self._buckets[key]

    def check(self, key: str) -> RateLimitResult:
        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            self._checks_since_evict += 1
            if (
                len(self._buckets) >= self.max_buckets
                or self._checks_since_evict >= 256
            ):
                self._evict_expired_locked(cutoff)
                self._checks_since_evict = 0

            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                oldest = bucket[0]
                retry_after = max(1, math.ceil((oldest + self.window_seconds) - now))
                return RateLimitResult(
                    allowed=False,
                    limit=self.max_requests,
                    remaining=0,
                    retry_after=retry_after,
                )

            bucket.append(now)
            remaining = max(0, self.max_requests - len(bucket))
            return RateLimitResult(
                allowed=True,
                limit=self.max_requests,
                remaining=remaining,
                retry_after=0,
            )

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._checks_since_evict = 0


def _extract_client_ip(
    request: Request,
    trusted_proxy_ips: frozenset[str] = frozenset(),
) -> str:
    peer_ip = request.client.host if (request.client and request.client.host) else ""
    if peer_ip and peer_ip in trusted_proxy_ips:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            first = forwarded_for.split(",")[0].strip()
            if first:
                return first
    if peer_ip:
        return peer_ip
    return "unknown"


_LOGIN_PATH = "/api/v1/admin/auth/login"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP sliding-window rate-limit middleware emitting ErrorEnvelope on 429."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        limiter: InMemoryRateLimiter,
        login_limiter: InMemoryRateLimiter | None = None,
        trusted_proxy_ips: Iterable[str] = (),
        enabled: bool = True,
    ) -> None:
        super().__init__(app)
        self.limiter = limiter
        self.login_limiter = login_limiter
        self.trusted_proxy_ips = frozenset(ip.strip() for ip in trusted_proxy_ips if ip.strip())
        self.enabled = enabled

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not self.enabled or request.method == "OPTIONS" or request.url.path == "/health":
            return await call_next(request)

        client_key = _extract_client_ip(request, self.trusted_proxy_ips)

        if (
            self.login_limiter is not None
            and request.method == "POST"
            and request.url.path == _LOGIN_PATH
        ):
            login_result = self.login_limiter.check(f"login:{client_key}")
            if not login_result.allowed:
                return build_error_response(
                    request,
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    code="RATE_LIMIT_EXCEEDED",
                    message="Çok fazla giriş denemesi yapıldı. Lütfen kısa süre sonra tekrar deneyin.",
                    details={"retry_after_seconds": login_result.retry_after},
                    headers={
                        "Retry-After": str(login_result.retry_after),
                        "X-RateLimit-Limit": str(login_result.limit),
                        "X-RateLimit-Remaining": "0",
                    },
                )

        result = self.limiter.check(client_key)
        if not result.allowed:
            return build_error_response(
                request,
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                code="RATE_LIMIT_EXCEEDED",
                message="Çok fazla istek gönderildi. Lütfen kısa süre sonra tekrar deneyin.",
                details={"retry_after_seconds": result.retry_after},
                headers={
                    "Retry-After": str(result.retry_after),
                    "X-RateLimit-Limit": str(result.limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        return response
