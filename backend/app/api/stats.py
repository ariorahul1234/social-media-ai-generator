"""Dashboard statistics and activity feed — computed only from the user's own data in this app.

No social-platform metrics (views, reach) exist here: the app never connects to social accounts.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, jobs_last_24h
from app.core.config import get_settings
from app.db import get_db
from app.models import GeneratedContent, GenerationJob, User, Video, VideoStatus
from app.schemas.api import ActivityItem, StatsOut

router = APIRouter(tags=["stats"])


def _day(dt: datetime) -> date:
    if dt.tzinfo is None:  # SQLite returns naive UTC datetimes
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).date()


def _series(stamps: list[datetime], days: list[date]) -> list[int]:
    counts = dict.fromkeys(days, 0)
    for s in stamps:
        d = _day(s)
        if d in counts:
            counts[d] += 1
    return [counts[d] for d in days]


@router.get("/stats", response_model=StatsOut)
def stats(
    days: int = Query(14, ge=7, le=60),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StatsOut:
    today = datetime.now(UTC).date()
    day_list = [today - timedelta(days=i) for i in range(days - 1, -1, -1)]
    since = datetime.combine(day_list[0], datetime.min.time(), tzinfo=UTC)

    def count(stmt) -> int:
        return db.scalar(stmt) or 0

    owned = Video.owner_id == user.id
    total_videos = count(select(func.count(Video.id)).where(owned))
    completed = count(select(func.count(Video.id)).where(owned, Video.status == VideoStatus.COMPLETED))
    failed = count(select(func.count(Video.id)).where(owned, Video.status == VideoStatus.FAILED))
    drafts_q = select(func.count(GeneratedContent.id)).join(Video).where(owned)
    total_drafts = count(drafts_q)
    edited = count(drafts_q.where(GeneratedContent.edited_output.is_not(None)))

    video_times = db.scalars(select(Video.created_at).where(owned, Video.created_at >= since)).all()
    draft_times = db.scalars(
        select(GeneratedContent.created_at).join(Video).where(owned, GeneratedContent.created_at >= since)
    ).all()
    job_times = db.scalars(
        select(GenerationJob.created_at).where(GenerationJob.owner_id == user.id, GenerationJob.created_at >= since)
    ).all()

    recent_jobs = db.execute(
        select(GenerationJob, Video)
        .join(Video, GenerationJob.video_id == Video.id)
        .where(GenerationJob.owner_id == user.id)
        .order_by(GenerationJob.created_at.desc())
        .limit(8)
    ).all()
    activity = [
        ActivityItem(
            job_id=j.id,
            video_id=v.id,
            video_title=v.topic or v.original_filename,
            job_type=j.job_type,
            state=j.state,
            error_code=j.error_code,
            target_count=len((j.payload or {}).get("targets", [])),
            field=(j.payload or {}).get("field"),
            at=j.finished_at or j.started_at or j.created_at,
        )
        for j, v in recent_jobs
    ]

    finished = completed + failed
    return StatsOut(
        total_videos=total_videos,
        completed_videos=completed,
        failed_videos=failed,
        success_rate=round(100 * completed / finished) if finished else None,
        total_drafts=total_drafts,
        edited_drafts=edited,
        jobs_last_24h=jobs_last_24h(db, user),
        daily_job_quota=get_settings().daily_job_quota,
        days=[d.isoformat() for d in day_list],
        videos_per_day=_series(list(video_times), day_list),
        drafts_per_day=_series(list(draft_times), day_list),
        jobs_per_day=_series(list(job_times), day_list),
        activity=activity,
    )
