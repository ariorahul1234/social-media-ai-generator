"""ORM → response-schema conversion."""

from __future__ import annotations

from app.models import GeneratedContent, GenerationJob, Video
from app.schemas.api import (
    AnalysisOut,
    FrameOut,
    GenerationOptions,
    HistoryItem,
    JobOut,
    ResultOut,
    UserOut,
    VideoOut,
)
from app.schemas.content import TARGETS, targets_for


def user_out(user) -> UserOut:
    return UserOut(id=user.id, email=user.email, created_at=user.created_at)


def options_out(video: Video) -> GenerationOptions:
    return GenerationOptions.model_construct(
        topic=video.topic,
        audience=video.audience,
        language=video.language,
        tone=video.tone,
        context=video.context,
        platforms=list(video.platforms or []),
        youtube_formats=list(video.youtube_formats or []),
    )


def job_out(job: GenerationJob) -> JobOut:
    return JobOut(
        id=job.id,
        video_id=job.video_id,
        job_type=job.job_type,
        state=job.state,
        stage=job.stage,
        progress=job.progress,
        targets=list((job.payload or {}).get("targets", [])),
        warnings=list(job.warnings or []),
        error_code=job.error_code,
        error_message=job.error_message,
        recoverable=job.recoverable,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


def video_out(video: Video, include_analysis: bool = True) -> VideoOut:
    latest = video.jobs[-1] if video.jobs else None
    analysis = None
    if include_analysis and video.analysis is not None:
        a = video.analysis
        analysis = AnalysisOut(
            transcript_status=a.transcript_status,
            transcript=a.transcript,
            transcript_language=a.transcript_language,
            visual_status=a.visual_status,
            visual_summary=a.visual_summary,
            visual_observations=list(a.visual_observations or []),
            on_screen_text=list(a.on_screen_text or []),
            frames=[FrameOut(index=f["index"], timestamp=f["timestamp"]) for f in (a.frames or [])],
            media_info=dict(a.media_info or {}),
            content_brief=dict(a.content_brief or {}),
            warnings=list(a.warnings or []),
            provider=a.provider,
            updated_at=a.updated_at,
        )
    return VideoOut(
        id=video.id,
        original_filename=video.original_filename,
        mime_type=video.mime_type,
        size_bytes=video.size_bytes,
        duration_seconds=video.duration_seconds,
        width=video.width,
        height=video.height,
        has_audio=video.has_audio,
        status=video.status,
        has_thumbnail=bool(video.thumbnail_key),
        options=options_out(video),
        created_at=video.created_at,
        updated_at=video.updated_at,
        latest_job=job_out(latest) if latest else None,
        analysis=analysis,
    )


def result_out(row: GeneratedContent) -> ResultOut:
    key = f"{row.platform}:{row.format}"
    return ResultOut(
        id=row.id,
        video_id=row.video_id,
        target=key,
        platform=row.platform,
        format=row.format,
        label=TARGETS[key].label if key in TARGETS else key,
        content=row.edited_output if row.edited_output is not None else row.output,
        original=row.output,
        is_edited=row.edited_output is not None,
        version=row.version,
        provider=row.provider,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def history_item(video: Video) -> HistoryItem:
    return HistoryItem(
        id=video.id,
        original_filename=video.original_filename,
        status=video.status,
        topic=video.topic,
        duration_seconds=video.duration_seconds,
        targets=targets_for(list(video.platforms or []), list(video.youtube_formats or [])),
        result_count=len(video.contents),
        has_thumbnail=bool(video.thumbnail_key),
        created_at=video.created_at,
    )
