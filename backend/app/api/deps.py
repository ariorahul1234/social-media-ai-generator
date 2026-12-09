"""Shared dependencies: authentication, ownership checks, quotas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, not_found
from app.core.security import decode_access_token
from app.db import get_db
from app.models import GeneratedContent, GenerationJob, User, Video

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or creds.scheme.lower() != "bearer":
        raise AppError("unauthorized", "Please sign in.", 401)
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise AppError("unauthorized", "Your session has expired. Please sign in again.", 401)
    return user


# Ownership checks return 404 (not 403) so other users' IDs are not revealed.
def owned_video(db: Session, user: User, video_id: str) -> Video:
    video = db.get(Video, video_id)
    if video is None or video.owner_id != user.id:
        raise not_found("Video")
    return video


def owned_job(db: Session, user: User, job_id: str) -> GenerationJob:
    job = db.get(GenerationJob, job_id)
    if job is None or job.owner_id != user.id:
        raise not_found("Job")
    return job


def owned_result(db: Session, user: User, result_id: str) -> GeneratedContent:
    row = db.get(GeneratedContent, result_id)
    if row is None or row.video.owner_id != user.id:
        raise not_found("Result")
    return row


def jobs_last_24h(db: Session, user: User) -> int:
    since = datetime.now(UTC) - timedelta(hours=24)
    return db.scalar(
        select(func.count(GenerationJob.id)).where(
            GenerationJob.owner_id == user.id, GenerationJob.created_at >= since
        )
    ) or 0


def enforce_daily_quota(db: Session, user: User) -> None:
    quota = get_settings().daily_job_quota
    if quota > 0 and jobs_last_24h(db, user) >= quota:
        raise AppError(
            "quota_exceeded",
            f"You have reached the limit of {quota} AI jobs per 24 hours. Please try again later.",
            429,
        )
