from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


_STRONG_JWT = "a" * 32
_STRONG_HMAC = "b" * 32


def _valid_prod_kwargs() -> dict:
    return {
        "app_env": "production",
        "admin_jwt_secret": _STRONG_JWT,
        "hmac_active_kid": "v1",
        "hmac_keys_json": json.dumps({"v1": _STRONG_HMAC}),
        "admin_refresh_cookie_secure": True,
        "cors_origins": ["https://admin.erciyes.edu.tr"],
    }


def test_development_allows_default_secrets() -> None:
    s = Settings(_env_file=None, app_env="development")
    assert s.app_env == "development"


def test_production_accepts_valid_config_and_builds_app() -> None:
    s = Settings(_env_file=None, **_valid_prod_kwargs())
    app = create_app(s)
    assert app.state.settings.app_env == "production"


def test_production_rejects_default_secrets_and_insecure_cookie() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, app_env="production")

    msg = str(exc_info.value)
    assert "ADMIN_JWT_SECRET" in msg
    assert "change_me" in msg
    assert "ADMIN_REFRESH_COOKIE_SECURE" in msg


def test_production_rejects_short_jwt_secret() -> None:
    kwargs = _valid_prod_kwargs()
    kwargs["admin_jwt_secret"] = "too_short_secret"

    with pytest.raises(ValidationError, match="at least 32 bytes"):
        Settings(_env_file=None, **kwargs)


def test_production_rejects_weak_or_missing_active_hmac_key() -> None:
    kwargs_short = _valid_prod_kwargs()
    kwargs_short["hmac_keys_json"] = json.dumps({"v1": "short"})
    with pytest.raises(ValidationError, match="HMAC key 'v1' must be at least 32 bytes"):
        Settings(_env_file=None, **kwargs_short)

    kwargs_missing_kid = _valid_prod_kwargs()
    kwargs_missing_kid["hmac_active_kid"] = "v2"
    with pytest.raises(ValidationError, match="HMAC_ACTIVE_KID 'v2'"):
        Settings(_env_file=None, **kwargs_missing_kid)

    kwargs_placeholder = _valid_prod_kwargs()
    kwargs_placeholder["hmac_keys_json"] = json.dumps({"v1": "change_me_" + "x" * 30})
    with pytest.raises(ValidationError, match="cannot contain default 'change_me'"):
        Settings(_env_file=None, **kwargs_placeholder)


def test_production_rejects_wildcard_cors_origin() -> None:
    kwargs = _valid_prod_kwargs()
    kwargs["cors_origins"] = ["https://admin.erciyes.edu.tr", "*"]

    with pytest.raises(ValidationError, match="CORS_ORIGINS cannot contain wildcard"):
        Settings(_env_file=None, **kwargs)
