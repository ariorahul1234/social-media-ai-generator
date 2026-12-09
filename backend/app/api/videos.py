from __future__ import annotations

import json
import shutil

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import enforce_daily_quota, get_current_user, owned_video
from app.api.serializers import job_out, result_out, video_out
from app.api.upload_validation import (
    EXT_MIME,
    check_declared_mime,
    check_extension,
    save_upload_to_temp,
)
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.db import get_db
from app.models import GenerationJob, JobState, User, Video, VideoStatus
from app.schemas.api import AnalyzeIn, GenerateIn, GenerationOptions, JobOut, ResultOut, VideoOut
from app.schemas.content import TARGETS, targets_for
from app.services import video_processor as vp
from app.services.exporter import export_json, export_markdown
from app.services.storage import StorageError, get_storage, video_prefix
from app.workers.runner import dispatch

router = APIRouter(prefix="/videos", tags=["videos"])

ACTIVE_STATES = (JobState.QUEUED, JobState.PROCESSING)


def _split(value: str | None) -> list[str]:
    if not value:
        return []
    value = value.strip()
    if value.startswith("["):
        try:
            return [str(v) for v in json.loads(value)]
        except json.JSONDecodeError:
            pass
    return [v for v in value.split(",") if v.strip()]


@router.post("", response_model=VideoOut, status_code=201)
def upload_video(
    request: Request,
    file: UploadFile = File(...),
    topic: str | None = Form(None),
    audience: str | None = Form(None),
    language: str = Form("auto"),
    tone: str | None = Form(None),
    context: str | None = Form(None),
    platforms: str | None = Form("youtube,instagram,tiktok,facebook"),
    youtube_formats: str | None = Form("shorts"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VideoOut:
    """Upload a video (multipart/form-data) with optional context and platform choices."""
    s = get_settings()
    limiter.check(f"upload:{user.id}", s.rate_limit_uploads_per_hour, 3600)

    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > s.max_upload_bytes + 1024 * 1024:
        raise AppError("file_too_large", f"The file is larger than the {s.max_upload_mb} MB limit.", 413)

    try:
        options = GenerationOptions(
            topic=topic, audience=audience, language=language or "auto", tone=tone, context=context,
            platforms=_split(platforms), youtube_formats=_split(youtube_formats),
        )
    except ValidationError as exc:
        raise AppError("validation_error", "Invalid generation options.",
                       422, [{"msg": e["msg"], "loc": list(e["loc"])} for e in exc.errors()]) from exc

    ext = check_extension(file.filename or "")
    check_declared_mime(file.content_type)
    tmp_path, size = save_upload_to_temp(file.file, ext)
    try:
        try:
            info = vp.probe(tmp_path)
            vp.validate_media(info)
        except vp.MediaError as exc:
            status = 500 if exc.code == "ffmpeg_missing" else 422
            raise AppError(exc.code, exc.message, status) from exc

        video = Video(
            owner_id=user.id,
            storage_key="",
            original_filename=(file.filename or "video")[-255:],
            mime_type=EXT_MIME[ext],
            size_bytes=size,
            duration_seconds=info.duration_seconds,
            width=info.width,
            height=info.height,
            has_audio=info.has_audio,
            status=VideoStatus.UPLOADED,
            **options.model_dump(),
        )
        db.add(video)
        db.flush()
        video.storage_key = f"{video_prefix(user.id, video.id)}/source{ext}"
        get_storage().put_file(video.storage_key, tmp_path, video.mime_type)
        db.commit()
    finally:
        shutil.rmtree(tmp_path.parent, ignore_errors=True)
    db.refresh(video)
    return video_out(video)


@router.get("/{video_id}", response_model=VideoOut)
def get_video(video_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> VideoOut:
    return video_out(owned_video(db, user, video_id))


def _start_job(db: Session, user: User, video: Video, job_type: str, targets: list[str]) -> GenerationJob:
    if any(j.state in ACTIVE_STATES for j in video.jobs):
        raise AppError("job_in_progress", "This video is already being processed.", 409)
    limiter.check(f"ai:{user.id}", get_settings().rate_limit_ai_per_hour, 3600)
    enforce_daily_quota(db, user)
    job = GenerationJob(
        video_id=video.id, owner_id=user.id, job_type=job_type, state=JobState.QUEUED,
        stage="queued", progress=0, payload={"targets": targets},
    )
    db.add(job)
    video.status = VideoStatus.QUEUED
    db.commit()
    dispatch(job.id)
    db.refresh(job)
    return job


@router.post("/{video_id}/analyze", response_model=JobOut, status_code=202)
def analyze_video(
    video_id: str,
    body: AnalyzeIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobOut:
    """Queue (or retry) full analysis + generation. Optionally update the options first."""
    video = owned_video(db, user, video_id)
    if body and body.options:
        for key, value in body.options.model_dump().items():
            setattr(video, key, value)
    targets = targets_for(list(video.platforms or []), list(video.youtube_formats or []))
    return job_out(_start_job(db, user, video, "analyze", targets))


@router.post("/{video_id}/generate", response_model=JobOut, status_code=202)
def generate_for_video(
    video_id: str,
    body: GenerateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobOut:
    """Generate (or fully re-generate) content for the given platforms using the saved analysis."""
    video = owned_video(db, user, video_id)
    if video.analysis is None:
        raise AppError("not_analyzed", "Analyse the video before generating content.", 409)
    targets = targets_for(body.platforms, body.youtube_formats)
    merged_platforms = list(dict.fromkeys([*(video.platforms or []), *body.platforms]))
    merged_formats = list(dict.fromkeys([*(video.youtube_formats or []),
                                         *(body.youtube_formats if "youtube" in body.platforms else [])]))
    video.platforms, video.youtube_formats = merged_platforms, merged_formats or ["shorts"]
    return job_out(_start_job(db, user, video, "generate", targets))


@router.get("/{video_id}/results", response_model=list[ResultOut])
def list_results(
    video_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ResultOut]:
    video = owned_video(db, user, video_id)
    order = list(TARGETS)
    rows = sorted(video.contents, key=lambda c: order.index(f"{c.platform}:{c.format}"))
    return [result_out(r) for r in rows]


@router.get("/{video_id}/export")
def export_video(
    video_id: str,
    format: str = "markdown",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    video = owned_video(db, user, video_id)
    stem = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in video.original_filename.rsplit(".", 1)[0])[:60]
    if format == "json":
        body, media, ext = export_json(video), "application/json", "json"
    elif format == "markdown":
        body, media, ext = export_markdown(video), "text/markdown; charset=utf-8", "md"
    else:
        raise AppError("validation_error", "format must be 'markdown' or 'json'.", 422)
    return Response(
        content=body, media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{stem or "export"}-social.{ext}"'},
    )


def _image(key: str | None) -> Response:
    if not key:
        raise AppError("not_found", "Image not found.", 404)
    try:
        data = get_storage().read_bytes(key)
    except StorageError as exc:
        raise AppError("not_found", "Image not found.", 404) from exc
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=300"})


@router.get("/{video_id}/thumbnail")
def get_thumbnail(video_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    return _image(owned_video(db, user, video_id).thumbnail_key)


@router.get("/{video_id}/frames/{index}")
def get_frame(
    video_id: str, index: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    video = owned_video(db, user, video_id)
    frames = (video.analysis.frames if video.analysis else []) or []
    frame = next((f for f in frames if f.get("index") == index), None)
    return _image(frame["key"] if frame else None)


@router.delete("/{video_id}", status_code=204)
def delete_video(video_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    """Permanently delete the video file, frames, analysis, jobs and generated content."""
    video = owned_video(db, user, video_id)
    if any(j.state == JobState.PROCESSING for j in video.jobs):
        raise AppError("job_in_progress", "Wait for processing to finish before deleting.", 409)
    get_storage().delete_prefix(video_prefix(video.owner_id, video.id))
    db.delete(video)
    db.commit()
    return Response(status_code=204)
