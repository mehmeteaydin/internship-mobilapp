from __future__ import annotations

import ipaddress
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


IPNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network


def _parse_trusted_proxies(raw_entries: Iterable[str]) -> tuple[IPNetwork, ...]:
    networks: list[IPNetwork] = []
    for raw in raw_entries:
        entry = raw.strip()
        if not entry:
            continue
        networks.append(ipaddress.ip_network(entry, strict=False))
    return tuple(networks)


def _is_trusted_ip(ip_str: str, trusted_networks: tuple[IPNetwork, ...]) -> bool:
    if not ip_str or not trusted_networks:
        return False
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return any(addr in net for net in trusted_networks)


def _extract_client_ip(
    request: Request,
    trusted_networks: tuple[IPNetwork, ...] = (),
) -> str:
    peer_ip = request.client.host if (request.client and request.client.host) else ""
    if peer_ip and _is_trusted_ip(peer_ip, trusted_networks):
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            candidates = [part.strip() for part in forwarded_for.split(",") if part.strip()]
            first_valid: str | None = None
            for candidate in reversed(candidates):
                try:
                    addr = ipaddress.ip_address(candidate)
                except ValueError:
                    continue
                canonical = str(addr)
                if first_valid is None:
                    first_valid = canonical
                if not any(addr in net for net in trusted_networks):
                    return canonical
            if first_valid is not None:
                return first_valid
    if peer_ip:
        return peer_ip
    return "unknown"


_LOGIN_PATH = "/api/v1/admin/auth/login"
_ADMIN_PREFIX = "/api/v1/admin/"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP sliding-window rate-limit middleware with separate buckets."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        limiter: InMemoryRateLimiter,
        public_get_limiter: InMemoryRateLimiter | None = None,
        admin_limiter: InMemoryRateLimiter | None = None,
        login_limiter: InMemoryRateLimiter | None = None,
        trusted_proxy_ips: Iterable[str] = (),
        enabled: bool = True,
    ) -> None:
        super().__init__(app)
        self.limiter = limiter
        self.public_get_limiter = public_get_limiter or limiter
        self.admin_limiter = admin_limiter or limiter
        self.login_limiter = login_limiter
        self.trusted_networks = _parse_trusted_proxies(trusted_proxy_ips)
        self.enabled = enabled

    def _too_many_response(
        self,
        request: Request,
        result: RateLimitResult,
        message: str,
    ) -> Response:
        return build_error_response(
            request,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message=message,
            details={"retry_after_seconds": result.retry_after},
            headers={
                "Retry-After": str(result.retry_after),
                "X-RateLimit-Limit": str(result.limit),
                "X-RateLimit-Remaining": "0",
            },
        )

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not self.enabled or request.method == "OPTIONS" or request.url.path == "/health":
            return await call_next(request)

        client_ip = _extract_client_ip(request, self.trusted_networks)
        path = request.url.path
        method = request.method.upper()

        if method == "POST" and path == _LOGIN_PATH and self.login_limiter is not None:
            chosen_limiter = self.login_limiter
            bucket_key = f"login:{client_ip}"
            err_msg = "Çok fazla giriş denemesi yapıldı. Lütfen kısa süre sonra tekrar deneyin."
        elif path.startswith(_ADMIN_PREFIX) or path == _ADMIN_PREFIX.rstrip("/"):
            chosen_limiter = self.admin_limiter
            bucket_key = f"admin:{client_ip}"
            err_msg = "Admin istek sınırı aşıldı. Lütfen kısa süre sonra tekrar deneyin."
        elif method in ("GET", "HEAD"):
            chosen_limiter = self.public_get_limiter
            bucket_key = f"public_get:{client_ip}"
            err_msg = "Çok fazla istek gönderildi. Lütfen kısa süre sonra tekrar deneyin."
        else:
            chosen_limiter = self.limiter
            bucket_key = f"public_post:{client_ip}"
            err_msg = "Çok fazla istek gönderildi. Lütfen kısa süre sonra tekrar deneyin."

        result = chosen_limiter.check(bucket_key)
        if not result.allowed:
            return self._too_many_response(request, result, err_msg)

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        return response
