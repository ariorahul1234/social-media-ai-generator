from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, jobs_last_24h
from app.core.config import get_settings
from app.db import get_db
from app.models import User, UserSettings
from app.schemas.api import SettingsIn, SettingsOut, UsageOut

router = APIRouter(tags=["settings"])


def _get_or_create(db: Session, user: User) -> UserSettings:
    if user.settings is None:
        user.settings = UserSettings(
            default_language="auto", default_tone="friendly", default_audience="",
            default_platforms=["youtube", "instagram", "tiktok", "facebook"], default_youtube_formats=["shorts"],
        )
        db.commit()
    return user.settings


def _out(s: UserSettings) -> SettingsOut:
    return SettingsOut(
        default_language=s.default_language,
        default_tone=s.default_tone,
        default_audience=s.default_audience,
        default_platforms=list(s.default_platforms or ["youtube", "instagram", "tiktok", "facebook"]),
        default_youtube_formats=list(s.default_youtube_formats or ["shorts"]),
    )


@router.get("/settings", response_model=SettingsOut)
def get_user_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SettingsOut:
    return _out(_get_or_create(db, user))


@router.put("/settings", response_model=SettingsOut)
def put_user_settings(
    body: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SettingsOut:
    s = _get_or_create(db, user)
    for key, value in body.model_dump().items():
        setattr(s, key, value)
    db.commit()
    return _out(s)


@router.get("/usage", response_model=UsageOut)
def usage(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UsageOut:
    cfg = get_settings()
    return UsageOut(
        jobs_last_24h=jobs_last_24h(db, user),
        daily_job_quota=cfg.daily_job_quota,
        max_upload_mb=cfg.max_upload_mb,
        max_duration_seconds=cfg.max_duration_seconds,
        ai_provider=cfg.ai_provider,
    )
