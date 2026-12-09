from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app import db as db_module
from app.core.config import get_settings
from app.schemas.content import targets_catalog
from app.services.video_processor import ffmpeg_available

router = APIRouter(tags=["meta"])


@router.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"name": "Social Media AI Generator API", "docs": "/docs", "health": "/api/v1/health"}


@router.get("/health")
def health() -> dict[str, Any]:
    """Liveness/readiness: database, FFmpeg and provider mode. No secrets are returned."""
    s = get_settings()
    db_ok = True
    try:
        with db_module.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    ff = ffmpeg_available()
    return {
        "status": "ok" if db_ok and ff else "degraded",
        "version": __version__,
        "database": "ok" if db_ok else "unreachable",
        "ffmpeg": "ok" if ff else "missing",
        "ai_provider": s.ai_provider,
        "demo_login": s.demo_login_enabled,
        "task_backend": s.task_backend,
        "storage_backend": s.storage_backend,
        "limits": {
            "max_upload_mb": s.max_upload_mb,
            "max_duration_seconds": s.max_duration_seconds,
            "allowed_extensions": sorted(s.allowed_extension_set),
        },
    }


@router.get("/platforms")
def platforms() -> list[dict[str, Any]]:
    """Supported platform/format targets and their editable fields."""
    return targets_catalog()
