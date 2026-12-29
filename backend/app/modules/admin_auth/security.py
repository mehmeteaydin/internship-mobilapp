from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt import PyJWTError

from app.core.errors import ApiError

_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32


def hash_password(password: str) -> str:
    """Hash a password with per-user salt using memory-hard scrypt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    dk_b64 = base64.b64encode(derived).decode("ascii")
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt_b64}${dk_b64}"


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time."""
    try:
        parts = password_hash.split("$")
        if len(parts) != 6 or parts[0] != "scrypt":
            return False
        n = int(parts[1])
        r = int(parts[2])
        p = int(parts[3])
        if n <= 0 or r <= 0 or p <= 0:
            return False
        salt = base64.b64decode(parts[4].encode("ascii"), validate=True)
        expected_dk = base64.b64decode(parts[5].encode("ascii"), validate=True)
        if not salt or not expected_dk:
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected_dk),
        )
        return hmac.compare_digest(derived, expected_dk)
    except (ValueError, TypeError, binascii.Error):
        return False


def generate_refresh_token() -> str:
    """Generate a high-entropy opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of a raw refresh token for database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# Precomputed once at import time so unknown-email logins perform the same scrypt work.
DUMMY_PASSWORD_HASH: str = hash_password("dummy-timing-equalizer-staj-yardimcisi")


def create_access_token(
    *,
    admin_id: str,
    email: str,
    role: str,
    secret: str,
    expire_minutes: int,
    now: datetime | None = None,
) -> str:
    """Issue a short-lived HS256 JWT access token for an authenticated admin."""
    issued_at = now or datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=expire_minutes)
    payload: dict[str, Any] = {
        "sub": admin_id,
        "email": email,
        "role": role,
        "type": "admin_access",
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str, *, secret: str) -> dict[str, Any]:
    """Decode and validate an HS256 admin access token with strict algorithm allow-list."""
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "sub", "jti", "type"]},
        )
    except PyJWTError as exc:
        raise ApiError(
            status_code=401,
            code="ADMIN_TOKEN_INVALID",
            message="Geçersiz veya süresi dolmuş yönetici oturumu.",
        ) from exc

    if payload.get("type") != "admin_access":
        raise ApiError(
            status_code=401,
            code="ADMIN_TOKEN_INVALID",
            message="Geçersiz veya süresi dolmuş yönetici oturumu.",
        )
    return payload
