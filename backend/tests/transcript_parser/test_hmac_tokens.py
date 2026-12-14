from __future__ import annotations

import base64
import hmac
import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import ApiError
from app.core.hmac_tokens import (
    compute_canonical_snapshot_hash,
    issue_document_authorization_token,
    issue_transcript_analysis_token,
    verify_document_authorization_token,
    verify_transcript_analysis_token,
)

KEY_V1 = "v1-secret-key-must-be-at-least-32-bytes-long!"
KEY_V2 = "v2-secret-key-must-be-at-least-32-bytes-long!"
KEYS = {"v1": KEY_V1, "v2": KEY_V2}


def _decode_jwt_parts(token: str) -> tuple[dict, dict, str]:
    h, p, s = token.split(".")
    header = json.loads(base64.urlsafe_b64decode(h + "=" * (-len(h) % 4)))
    payload = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    return header, payload, s


def test_canonical_hash_is_deterministic_and_tamper_sensitive() -> None:
    snap_a = {"b": 2, "a": {"z": "İş", "y": 1}}
    snap_b = {"a": {"y": 1, "z": "İş"}, "b": 2}
    snap_tampered = {"a": {"y": 1, "z": "FF"}, "b": 2}

    h1 = compute_canonical_snapshot_hash(snap_a)
    h2 = compute_canonical_snapshot_hash(snap_b)
    h3 = compute_canonical_snapshot_hash(snap_tampered)
    assert h1 == h2
    assert len(h1) == 64
    assert h1 != h3


def test_transcript_analysis_token_roundtrip_expiry_and_hash_binding() -> None:
    now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    snap_hash = compute_canonical_snapshot_hash({"current_class_year": 2})

    token = issue_transcript_analysis_token(
        analysis_hash=snap_hash,
        keys=KEYS,
        active_kid="v1",
        expire_minutes=15,
        now=now,
    )
    claims = verify_transcript_analysis_token(
        token,
        keys=KEYS,
        expected_analysis_hash=snap_hash,
        now=now + timedelta(minutes=14),
    )
    assert claims.analysis_hash == snap_hash
    assert claims.kid == "v1"
    assert claims.aud == "eligibility_evaluate"

    # Hash mismatch rejected
    with pytest.raises(ApiError) as hash_err:
        verify_transcript_analysis_token(
            token,
            keys=KEYS,
            expected_analysis_hash="0" * 64,
            now=now + timedelta(minutes=1),
        )
    assert hash_err.value.status_code == 401
    assert hash_err.value.code == "TRANSCRIPT_TOKEN_INVALID"

    # Expired after 15 minutes rejected
    with pytest.raises(ApiError) as exp_err:
        verify_transcript_analysis_token(
            token,
            keys=KEYS,
            expected_analysis_hash=snap_hash,
            now=now + timedelta(minutes=15, seconds=1),
        )
    assert exp_err.value.status_code == 401
    assert exp_err.value.code == "TRANSCRIPT_TOKEN_INVALID"


def test_document_authorization_token_has_no_pii_and_enforces_rules_and_periods() -> None:
    now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    snap_hash = compute_canonical_snapshot_hash({"isg1": "AA"})

    token = issue_document_authorization_token(
        analysis_hash=snap_hash,
        rule_set_id="rs-v31",
        rule_version="v3.1.0",
        eligible_period_ids=["Y1_SUM", "Y2_SEM", "Y2_SUM"],
        keys=KEYS,
        active_kid="v1",
        expire_minutes=10,
        now=now,
    )

    _, raw_payload, _ = _decode_jwt_parts(token)
    assert set(raw_payload.keys()) == {
        "iss",
        "aud",
        "token_type",
        "iat",
        "exp",
        "jti",
        "analysis_hash",
        "rule_set_id",
        "rule_version",
        "eligible_period_ids",
    }

    # Valid period & rule version passes
    claims = verify_document_authorization_token(
        token,
        keys=KEYS,
        active_rule_set_id="rs-v31",
        active_rule_version="v3.1.0",
        requested_period_id="Y2_SUM",
        now=now + timedelta(minutes=5),
    )
    assert claims.rule_version == "v3.1.0"
    assert "Y2_SUM" in claims.eligible_period_ids

    # Rule version changed -> 409 RULE_VERSION_CHANGED
    with pytest.raises(ApiError) as rule_err:
        verify_document_authorization_token(
            token,
            keys=KEYS,
            active_rule_set_id="rs-v32",
            active_rule_version="v3.2.0",
            requested_period_id="Y2_SUM",
            now=now + timedelta(minutes=1),
        )
    assert rule_err.value.status_code == 409
    assert rule_err.value.code == "RULE_VERSION_CHANGED"

    # Unauthorized period -> 403 PERIOD_NOT_AUTHORIZED
    with pytest.raises(ApiError) as period_err:
        verify_document_authorization_token(
            token,
            keys=KEYS,
            active_rule_set_id="rs-v31",
            active_rule_version="v3.1.0",
            requested_period_id="Y1_SEM",
            now=now + timedelta(minutes=1),
        )
    assert period_err.value.status_code == 403
    assert period_err.value.code == "PERIOD_NOT_AUTHORIZED"

    # Expired after 10 minutes -> 401 DOCUMENT_AUTHORIZATION_INVALID
    with pytest.raises(ApiError) as exp_err:
        verify_document_authorization_token(
            token,
            keys=KEYS,
            active_rule_set_id="rs-v31",
            active_rule_version="v3.1.0",
            requested_period_id="Y2_SUM",
            now=now + timedelta(minutes=10),
        )
    assert exp_err.value.status_code == 401
    assert exp_err.value.code == "DOCUMENT_AUTHORIZATION_INVALID"


def test_algorithm_allow_list_tampering_and_cross_token_replay_rejected() -> None:
    now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    snap_hash = compute_canonical_snapshot_hash({"k": 1})

    t_token = issue_transcript_analysis_token(
        analysis_hash=snap_hash,
        keys=KEYS,
        active_kid="v1",
        now=now,
    )
    d_token = issue_document_authorization_token(
        analysis_hash=snap_hash,
        rule_set_id="rs-1",
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=KEYS,
        active_kid="v1",
        now=now,
    )

    # Cross-token replay blocked
    with pytest.raises(ApiError) as cross1:
        verify_document_authorization_token(t_token, keys=KEYS, now=now)
    assert cross1.value.status_code == 401
    assert cross1.value.code == "DOCUMENT_AUTHORIZATION_INVALID"

    with pytest.raises(ApiError) as cross2:
        verify_transcript_analysis_token(d_token, keys=KEYS, now=now)
    assert cross2.value.status_code == 401
    assert cross2.value.code == "TRANSCRIPT_TOKEN_INVALID"

    # Tampered payload rejected
    h_b64, p_b64, s_b64 = d_token.split(".")
    tampered_payload = base64.urlsafe_b64encode(
        json.dumps(
            {
                "iss": "staj-yardimcisi",
                "aud": "document_generate",
                "token_type": "document_authorization",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=10)).timestamp()),
                "jti": "tampered",
                "analysis_hash": snap_hash,
                "rule_set_id": "rs-1",
                "rule_version": "v3.1.0",
                "eligible_period_ids": ["Y1_SEM", "Y2_SUM"],
            }
        ).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    with pytest.raises(ApiError) as tamper_err:
        verify_document_authorization_token(f"{h_b64}.{tampered_payload}.{s_b64}", keys=KEYS, now=now)
    assert tamper_err.value.code == "DOCUMENT_AUTHORIZATION_INVALID"

    # Forged alg=none rejected
    none_header = base64.urlsafe_b64encode(
        json.dumps({"alg": "none", "typ": "JWT", "kid": "v1"}).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    with pytest.raises(ApiError):
        verify_document_authorization_token(f"{none_header}.{p_b64}.{s_b64}", keys=KEYS, now=now)

    # Forged alg=HS512 with valid SHA-512 HMAC rejected because alg != HS256
    hs512_header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS512", "typ": "JWT", "kid": "v1"}).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    hs512_sig = base64.urlsafe_b64encode(
        hmac.new(KEY_V1.encode("utf-8"), f"{hs512_header}.{p_b64}".encode("ascii"), hashlib.sha512).digest()
    ).rstrip(b"=").decode("ascii")
    with pytest.raises(ApiError):
        verify_document_authorization_token(
            f"{hs512_header}.{p_b64}.{hs512_sig}",
            keys=KEYS,
            now=now,
        )

    # Malformed token
    with pytest.raises(ApiError):
        verify_document_authorization_token("not.valid", keys=KEYS, now=now)


def test_kid_key_rotation_and_revocation() -> None:
    now = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc)
    snap_hash = compute_canonical_snapshot_hash({"k": "rot"})

    # Issued under v1
    tok_v1 = issue_document_authorization_token(
        analysis_hash=snap_hash,
        rule_set_id="rs-1",
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=KEYS,
        active_kid="v1",
        now=now,
    )
    # Issued under v2
    tok_v2 = issue_document_authorization_token(
        analysis_hash=snap_hash,
        rule_set_id="rs-1",
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=KEYS,
        active_kid="v2",
        now=now,
    )

    # Both valid during dual-key window
    assert verify_document_authorization_token(tok_v1, keys=KEYS, now=now).kid == "v1"
    assert verify_document_authorization_token(tok_v2, keys=KEYS, now=now).kid == "v2"

    # After v1 is removed from active keys, v1 fails while v2 continues to succeed
    rotated_only_v2 = {"v2": KEY_V2}
    assert verify_document_authorization_token(tok_v2, keys=rotated_only_v2, now=now).kid == "v2"
    with pytest.raises(ApiError) as revoked_err:
        verify_document_authorization_token(tok_v1, keys=rotated_only_v2, now=now)
    assert revoked_err.value.code == "DOCUMENT_AUTHORIZATION_INVALID"

    # Weak keys (< 32 bytes) refused on issuance
    with pytest.raises(ValueError):
        issue_transcript_analysis_token(
            analysis_hash=snap_hash,
            keys={"weak": "too-short"},
            active_kid="weak",
            now=now,
        )
