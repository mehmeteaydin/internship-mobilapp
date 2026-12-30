from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel, ValidationError

from app.core.errors import ApiError

TOKEN_ISSUER = "staj-yardimcisi"
MIN_HMAC_SECRET_BYTES = 32


class TranscriptTokenClaims(BaseModel):
    iss: str
    aud: str
    token_type: str
    iat: int
    exp: int
    jti: str
    kid: str
    analysis_hash: str
    # Class year computed by the server when it contradicts the year printed on the transcript.
    computed_class_year: int | None = None


class DocumentAuthorizationClaims(BaseModel):
    iss: str
    aud: str
    token_type: str
    iat: int
    exp: int
    jti: str
    kid: str
    analysis_hash: str
    rule_set_id: str
    rule_version: str
    eligible_period_ids: list[str]


def compute_canonical_snapshot_hash(snapshot: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hex digest over sorted compact JSON."""
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    if not segment or any(ch.isspace() for ch in segment):
        raise ValueError("Empty or whitespace base64url segment")
    padding = "=" * (-len(segment) % 4)
    return base64.b64decode((segment + padding).encode("ascii"), altchars=b"-_", validate=True)


def _require_key_bytes(keys: dict[str, str], kid: str) -> bytes:
    if kid not in keys:
        raise ValueError(f"HMAC key id '{kid}' not configured")
    secret_bytes = keys[kid].encode("utf-8")
    if len(secret_bytes) < MIN_HMAC_SECRET_BYTES:
        raise ValueError(
            f"HMAC secret for kid '{kid}' must be at least {MIN_HMAC_SECRET_BYTES} bytes"
        )
    return secret_bytes


def _sign_hs256_jws(
    payload: dict[str, Any],
    *,
    keys: dict[str, str],
    active_kid: str,
) -> str:
    secret_bytes = _require_key_bytes(keys, active_kid)
    header = {"alg": "HS256", "typ": "JWT", "kid": active_kid}
    header_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(secret_bytes, signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def _verify_hs256_jws(
    token: str,
    *,
    keys: dict[str, str],
    error_code: str,
    error_message: str,
    now: datetime | None = None,
) -> tuple[dict[str, Any], str]:
    def _fail() -> ApiError:
        return ApiError(status_code=401, code=error_code, message=error_message)

    if not isinstance(token, str):
        raise _fail()
    parts = token.strip().split(".")
    if len(parts) != 3 or any(not p for p in parts):
        raise _fail()

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        received_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except (ValueError, binascii.Error, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _fail() from exc

    if not isinstance(header, dict) or not isinstance(payload, dict):
        raise _fail()

    # Strict algorithm allow-list: never trust 'none' or asymmetric/other algorithms.
    if header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise _fail()

    kid = header.get("kid")
    if not isinstance(kid, str) or kid not in keys:
        raise _fail()

    secret_bytes = keys[kid].encode("utf-8")
    if len(secret_bytes) < MIN_HMAC_SECRET_BYTES:
        raise _fail()

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret_bytes, signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(expected_sig, received_sig):
        raise _fail()

    if payload.get("iss") != TOKEN_ISSUER:
        raise _fail()

    iat = payload.get("iat")
    exp = payload.get("exp")
    jti = payload.get("jti")
    if (
        not isinstance(iat, int)
        or isinstance(iat, bool)
        or not isinstance(exp, int)
        or isinstance(exp, bool)
        or not isinstance(jti, str)
        or not jti
    ):
        raise _fail()

    now_ts = int((now or datetime.now(timezone.utc)).timestamp())
    if exp <= now_ts:
        raise _fail()

    return payload, kid


def issue_transcript_analysis_token(
    *,
    analysis_hash: str,
    keys: dict[str, str],
    active_kid: str,
    computed_class_year: int | None = None,
    expire_minutes: int = 15,
    now: datetime | None = None,
) -> str:
    """Issue a short-lived zero-PII HS256 transcript analysis token."""
    issued_at = now or datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=expire_minutes)
    payload: dict[str, Any] = {
        "iss": TOKEN_ISSUER,
        "aud": "eligibility_evaluate",
        "token_type": "transcript_analysis",
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": uuid.uuid4().hex,
        "analysis_hash": analysis_hash,
    }
    if computed_class_year is not None:
        payload["computed_class_year"] = computed_class_year
    return _sign_hs256_jws(payload, keys=keys, active_kid=active_kid)


def verify_transcript_analysis_token(
    token: str,
    *,
    keys: dict[str, str],
    expected_analysis_hash: str | None = None,
    now: datetime | None = None,
) -> TranscriptTokenClaims:
    """Verify transcript_analysis_token and optional canonical snapshot hash binding."""
    err_msg = (
        "Transkript doğrulama jetonu geçersiz veya süresi dolmuş. "
        "Lütfen transkriptinizi yeniden yükleyin."
    )
    payload, kid = _verify_hs256_jws(
        token,
        keys=keys,
        error_code="TRANSCRIPT_TOKEN_INVALID",
        error_message=err_msg,
        now=now,
    )
    if (
        payload.get("aud") != "eligibility_evaluate"
        or payload.get("token_type") != "transcript_analysis"
    ):
        raise ApiError(status_code=401, code="TRANSCRIPT_TOKEN_INVALID", message=err_msg)

    try:
        claims = TranscriptTokenClaims.model_validate({**payload, "kid": kid})
    except ValidationError as exc:
        raise ApiError(status_code=401, code="TRANSCRIPT_TOKEN_INVALID", message=err_msg) from exc

    if expected_analysis_hash is not None and not hmac.compare_digest(
        claims.analysis_hash,
        expected_analysis_hash,
    ):
        raise ApiError(
            status_code=401,
            code="TRANSCRIPT_TOKEN_INVALID",
            message="Transkript özet imzası eşleşmiyor. Lütfen transkriptinizi yeniden yükleyin.",
        )
    return claims


def issue_document_authorization_token(
    *,
    analysis_hash: str,
    rule_set_id: str,
    rule_version: str,
    eligible_period_ids: list[str],
    keys: dict[str, str],
    active_kid: str,
    expire_minutes: int = 10,
    now: datetime | None = None,
) -> str:
    """Issue a short-lived zero-PII HS256 document authorization token."""
    issued_at = now or datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=expire_minutes)
    payload: dict[str, Any] = {
        "iss": TOKEN_ISSUER,
        "aud": "document_generate",
        "token_type": "document_authorization",
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": uuid.uuid4().hex,
        "analysis_hash": analysis_hash,
        "rule_set_id": rule_set_id,
        "rule_version": rule_version,
        "eligible_period_ids": list(eligible_period_ids),
    }
    return _sign_hs256_jws(payload, keys=keys, active_kid=active_kid)


def verify_document_authorization_token(
    token: str,
    *,
    keys: dict[str, str],
    active_rule_set_id: str | None = None,
    active_rule_version: str | None = None,
    requested_period_id: str | None = None,
    now: datetime | None = None,
) -> DocumentAuthorizationClaims:
    """Verify document_authorization_token, active rule version, and authorized period."""
    invalid_msg = "Değerlendirme süreniz doldu, lütfen transkriptinizi yeniden doğrulayın."
    payload, kid = _verify_hs256_jws(
        token,
        keys=keys,
        error_code="DOCUMENT_AUTHORIZATION_INVALID",
        error_message=invalid_msg,
        now=now,
    )
    if (
        payload.get("aud") != "document_generate"
        or payload.get("token_type") != "document_authorization"
    ):
        raise ApiError(
            status_code=401,
            code="DOCUMENT_AUTHORIZATION_INVALID",
            message=invalid_msg,
        )

    try:
        claims = DocumentAuthorizationClaims.model_validate({**payload, "kid": kid})
    except ValidationError as exc:
        raise ApiError(
            status_code=401,
            code="DOCUMENT_AUTHORIZATION_INVALID",
            message=invalid_msg,
        ) from exc

    if (active_rule_set_id is not None and claims.rule_set_id != active_rule_set_id) or (
        active_rule_version is not None and claims.rule_version != active_rule_version
    ):
        raise ApiError(
            status_code=409,
            code="RULE_VERSION_CHANGED",
            message="Staj kuralları güncellendi, lütfen uygunluğunuzu yeniden hesaplayın.",
            details={
                "token_rule_version": claims.rule_version,
                "active_rule_version": active_rule_version,
            },
        )

    if requested_period_id is not None and requested_period_id not in claims.eligible_period_ids:
        raise ApiError(
            status_code=403,
            code="PERIOD_NOT_AUTHORIZED",
            message="Seçilen dönem mevcut uygunluk değerlendirmenizde yetkili değil.",
            details={"requested_period_id": requested_period_id},
        )

    return claims
