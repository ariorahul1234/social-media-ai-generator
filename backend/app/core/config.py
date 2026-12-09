"""Application configuration, loaded from environment variables and `.env` files.

Every value has a safe local-development default so the app can start with no
configuration at all (SQLite + local private storage + in-process worker +
mock AI provider). Production deployments override these via environment
variables; see `.env.example` in the repository root.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent
DEV_JWT_SECRET = "dev-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(REPO_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- General -----------------------------------------------------------
    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # --- Database ----------------------------------------------------------
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'app.db').as_posix()}"
    db_auto_migrate: bool = True

    # --- Auth --------------------------------------------------------------
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expires_minutes: int = 60 * 24 * 7
    # Demo login: any email + any password signs in (the account is created on first use).
    # Unset = on in development, off otherwise. Never allowed in production.
    demo_login: bool | None = None

    # --- Storage -----------------------------------------------------------
    storage_backend: Literal["local", "s3"] = "local"
    storage_dir: str = str(BACKEND_DIR / "data" / "storage")
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    s3_region: str = "us-east-1"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""

    # --- Background jobs ---------------------------------------------------
    # thread: in-process worker pool (local dev, single instance)
    # celery: Redis + Celery worker (production / multi-instance)
    # sync:   run jobs inline inside the request (tests only)
    task_backend: Literal["thread", "celery", "sync"] = "thread"
    worker_concurrency: int = 2
    redis_url: str = "redis://localhost:6379/0"

    # --- AI provider -------------------------------------------------------
    ai_provider: Literal["mock", "openai"] = "mock"
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_transcribe_model: str = "whisper-1"
    openai_vision_model: str = "gpt-4.1-mini"
    openai_text_model: str = "gpt-4.1-mini"
    openai_timeout_seconds: float = 120.0
    openai_max_retries: int = 2

    # --- Media processing --------------------------------------------------
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    max_upload_mb: int = 500
    max_duration_seconds: int = 900
    min_duration_seconds: float = 1.0
    allowed_extensions: str = ".mp4,.mov,.m4v,.webm,.mkv,.avi"
    frame_sample_count: int = 8
    frame_max_width: int = 768
    transcript_max_chars: int = 15000
    max_audio_upload_mb: int = 24

    # --- Limits ------------------------------------------------------------
    rate_limit_uploads_per_hour: int = 20
    rate_limit_ai_per_hour: int = 60
    rate_limit_auth_per_minute: int = 10
    daily_job_quota: int = 30

    @model_validator(mode="after")
    def _validate(self) -> Settings:
        if self.app_env == "production" and self.demo_login:
            raise ValueError("DEMO_LOGIN cannot be enabled when APP_ENV=production.")
        if self.app_env == "production" and self.jwt_secret == DEV_JWT_SECRET:
            raise ValueError("JWT_SECRET must be set to a long random value in production.")
        if self.ai_provider == "openai" and not self.openai_api_key:
            raise ValueError(
                "AI_PROVIDER=openai requires OPENAI_API_KEY. Set the key or use AI_PROVIDER=mock."
            )
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("STORAGE_BACKEND=s3 requires S3_BUCKET.")
        if self.frame_sample_count < 1 or self.frame_sample_count > 20:
            raise ValueError("FRAME_SAMPLE_COUNT must be between 1 and 20.")
        return self

    @property
    def demo_login_enabled(self) -> bool:
        if self.app_env == "production":
            return False
        return self.app_env == "development" if self.demo_login is None else self.demo_login

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_extension_set(self) -> set[str]:
        return {e.strip().lower() for e in self.allowed_extensions.split(",") if e.strip()}

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
