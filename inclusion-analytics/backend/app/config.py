"""
Pydantic Settings — single source of truth for all environment variables.

All settings are read from the .env file (or real environment variables).
No secrets should ever be hard-coded here.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App & Environment ────────────────────────────────────────────────
    environment: str = "development"
    debug: bool = False
    app_name: str = "Inclusion Analytics Platform"
    app_version: str = "0.1.0"

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def is_staging(self) -> bool:
        return self.environment.lower() == "staging"

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in ("development", "dev")

    @property
    def is_test(self) -> bool:
        return self.environment.lower() in ("test", "testing")

    # ── Database ─────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://inclusion_user:changeme@localhost:5432/inclusion_db"

    @property
    def async_database_url(self) -> str:
        url = self.database_url
        if url.startswith("sqlite+aiosqlite:///") and not (len(url) > 22 and url[21] == ":") and not url.startswith("sqlite+aiosqlite:////"):
            rel_path = url[len("sqlite+aiosqlite:///"):]
            if rel_path.startswith("./"):
                rel_path = rel_path[2:]
            abs_db_path = (BACKEND_DIR / rel_path).resolve()
            return f"sqlite+aiosqlite:///{abs_db_path.as_posix()}"
        return url

    @property
    def sync_database_url(self) -> str:
        url = self.database_url.replace(
            "postgresql+asyncpg://", "postgresql+psycopg2://"
        )
        url = url.replace("sqlite+aiosqlite://", "sqlite://")
        if url.startswith("sqlite:///") and not (len(url) > 11 and url[10] == ":") and not url.startswith("sqlite:////"):
            rel_path = url[len("sqlite:///"):]
            if rel_path.startswith("./"):
                rel_path = rel_path[2:]
            abs_db_path = (BACKEND_DIR / rel_path).resolve()
            return f"sqlite:///{abs_db_path.as_posix()}"
        return url

    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_pre_ping: bool = True

    # ── Redis ─────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Security & JWT ───────────────────────────────────────────────────
    secret_key: str = "CHANGE_ME_generate_with_openssl_rand_hex_32"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15        # 15 min access token
    refresh_token_expire_days: int = 7           # 7 day refresh token
    session_absolute_lifetime_days: int = 30     # Absolute session limit
    session_idle_timeout_hours: int = 24         # Idle session limit

    # ── Cookies & CSRF ────────────────────────────────────────────────────
    cookie_secure: bool | None = None  # Auto-configured based on environment
    cookie_samesite: str = "lax"
    cookie_domain: str | None = None

    @property
    def is_cookie_secure(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production or self.is_staging

    # ── Password Policy & Account Lockout ────────────────────────────────
    min_password_length: int = 12
    max_failed_logins: int = 5
    lockout_duration_minutes: int = 15

    # ── 2FA & Field Encryption ───────────────────────────────────────────
    totp_2fa_enabled: bool = False
    field_encryption_key: str | None = None

    # ── Request Limits & Timeouts ────────────────────────────────────────
    max_request_size_bytes: int = 15 * 1024 * 1024  # 15 MB
    request_timeout_seconds: float = 30.0

    # ── CORS ─────────────────────────────────────────────────────────────
    allowed_origins: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    # ── Fail-fast validation ──────────────────────────────────────────────
    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        env = self.environment.lower()
        if env in ("production", "staging"):
            if not self.secret_key or self.secret_key.startswith("CHANGE_ME") or len(self.secret_key) < 32:
                raise ValueError(
                    "FATAL SECURITY CONFIGURATION: In production and staging environments, "
                    "SECRET_KEY must be a cryptographically strong secret with at least 32 characters. "
                    "Cannot use the default placeholder 'CHANGE_ME_...'."
                )
        return self

    # ── Privacy & RBAC ────────────────────────────────────────────────────
    privacy_suppression_threshold: int = 5
    viewer_can_see_pay_gap: bool = False
    individual_explanations_enabled: bool = True

    # ── Inclusion Reports ─────────────────────────────────────────────────
    report_storage_dir: str = str(BACKEND_DIR / "storage" / "reports")
    report_link_ttl_seconds: int = 900  # 15 minutes for expiring signed URLs

    # ── ML Runtime & Settings ─────────────────────────────────────────────
    ml_model_name: str = "attrition_platform"
    ml_model_version: str = "1.0.0"
    ml_request_timeout_seconds: float = 15.0

    # ── Admin seed ────────────────────────────────────────────────────────
    first_admin_email: str = "admin@example.com"
    first_admin_password: str = "changeme"


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — call this everywhere instead of Settings()."""
    return Settings()
