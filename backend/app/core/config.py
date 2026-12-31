from __future__ import annotations

import json
from functools import lru_cache
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_version: str = "0.1.0"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/staj_yardimcisi"

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    admin_jwt_secret: str = "change_me_min_32_bytes_admin_jwt_secret"
    admin_access_token_expire_minutes: int = 15
    admin_refresh_token_expire_days: int = 7
    admin_refresh_cookie_name: str = "staj_admin_refresh"
    admin_refresh_cookie_secure: bool = False
    admin_refresh_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    admin_refresh_cookie_path: str = "/api/v1/admin/auth"

    hmac_active_kid: str = "v1"
    hmac_keys_json: str = '{"v1":"change_me_min_32_bytes_hmac_secret"}'
    transcript_token_expire_minutes: int = 15
    document_token_expire_minutes: int = 10

    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = 60
    rate_limit_public_get_requests_per_minute: int = 300
    admin_rate_limit_requests_per_minute: int = 120
    login_rate_limit_requests_per_minute: int = 10
    trusted_proxy_ips: Annotated[list[str], NoDecode] = Field(default_factory=list)
    max_upload_bytes: int = 5_242_880
    max_pdf_pages: int = 20
    pdf_parse_timeout_seconds: float = 15.0
    tmpfs_dir: str = "/tmp/staj_docs"
    templates_storage_dir: str = "storage/templates"
    libreoffice_timeout_seconds: int = 30
    libreoffice_max_concurrency: int = 2
    libreoffice_queue_timeout_seconds: float = 15.0

    rag_llm_api_url: str = ""
    rag_llm_api_key: str = ""
    rag_llm_model: str = "gpt-4o-mini"
    rag_embedded_worker_enabled: bool = True
    rag_embedded_worker_poll_seconds: float = 2.0

    @field_validator("cors_origins", "trusted_proxy_ips", mode="before")
    @classmethod
    def _parse_str_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in stripped.split(",") if item.strip()]
        raise ValueError("value must be a list or comma-separated string")

    @property
    def hmac_keys(self) -> dict[str, str]:
        parsed = json.loads(self.hmac_keys_json)
        if not isinstance(parsed, dict):
            raise ValueError("HMAC_KEYS_JSON must decode to an object mapping kid -> secret")
        return {str(k): str(v) for k, v in parsed.items()}

    @model_validator(mode="after")
    def _validate_production_security(self) -> Settings:
        if self.app_env.strip().lower() != "production":
            return self

        errors: list[str] = []

        jwt_secret = self.admin_jwt_secret.strip()
        if "change_me" in jwt_secret.lower():
            errors.append("ADMIN_JWT_SECRET cannot contain default 'change_me' placeholder in production")
        if len(jwt_secret.encode("utf-8")) < 32:
            errors.append("ADMIN_JWT_SECRET must be at least 32 bytes in production")

        try:
            keys = self.hmac_keys
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append(f"HMAC_KEYS_JSON is invalid in production: {exc}")
            keys = {}

        if not keys:
            errors.append("HMAC_KEYS_JSON must define at least one key in production")
        else:
            if self.hmac_active_kid not in keys:
                errors.append(f"HMAC_ACTIVE_KID '{self.hmac_active_kid}' is not present in HMAC_KEYS_JSON")
            for kid, secret in keys.items():
                if "change_me" in secret.lower():
                    errors.append(f"HMAC key '{kid}' cannot contain default 'change_me' placeholder in production")
                if len(secret.encode("utf-8")) < 32:
                    errors.append(f"HMAC key '{kid}' must be at least 32 bytes in production")

        if not self.admin_refresh_cookie_secure:
            errors.append("ADMIN_REFRESH_COOKIE_SECURE must be true in production")

        if any(origin.strip() == "*" for origin in self.cors_origins):
            errors.append("CORS_ORIGINS cannot contain wildcard '*' in production")

        if errors:
            raise ValueError("Production configuration invalid: " + "; ".join(errors))

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
