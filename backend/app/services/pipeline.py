"""Background job execution: preprocess → transcribe → analyse visuals → brief → generate.

Runs in a Celery worker, an in-process thread, or inline (tests) — see
``app.workers.runner``. Each job uses its own DB session and its own temporary
directory, which is always removed afterwards.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app import db as db_module
from app.models import GeneratedContent, GenerationJob, JobState, Video, VideoAnalysis, VideoStatus
from app.schemas.content import TARGETS
from app.services import video_processor as vp
from app.services.content_brief import build_brief
from app.services.platform_generator import GenerationError, get_generator
from app.services.storage import StorageError, get_storage, video_prefix
from app.services.transcription import get_transcriber
from app.services.visual_analysis import get_visual_analyzer

logger = logging.getLogger(__name__)


class JobFailure(Exception):
    def __init__(self, code: str, message: str, recoverable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.recoverable = recoverable


def video_options(video: Video) -> dict[str, Any]:
    return {
        "topic": video.topic,
        "audience": video.audience,
        "language": video.language,
        "tone": video.tone,
        "context": video.context,
    }


def _now() -> datetime:
    return datetime.now(UTC)


class _JobContext:
    def __init__(self, db: Session, job: GenerationJob, video: Video) -> None:
        self.db, self.job, self.video = db, job, video

    def stage(self, stage: str, progress: int, video_status: str | None = None) -> None:
        self.job.stage = stage
        self.job.progress = progress
        if video_status:
            self.video.status = video_status
        self.db.commit()
        logger.info("job stage", extra={"job_id": self.job.id, "stage": stage})


def run_job(job_id: str) -> None:
    db = db_module.SessionLocal()
    try:
        job = db.get(GenerationJob, job_id)
        if job is None:
            logger.warning("job not found", extra={"job_id": job_id})
            return
        if job.state in (JobState.COMPLETED, JobState.FAILED):
            return  # idempotent: a redelivered task does not re-run a finished job
        video = db.get(Video, job.video_id)
        if video is None:
            job.state = JobState.FAILED
            job.error_code, job.error_message = "video_deleted", "The video was deleted."
            db.commit()
            return

        job.state = JobState.PROCESSING
        job.started_at = _now()
        job.error_code = job.error_message = None
        db.commit()
        ctx = _JobContext(db, job, video)
        try:
            if job.job_type == "analyze":
                _analyze(ctx)
            _generate(ctx)
            job.state = JobState.COMPLETED
            job.stage = "done"
            job.progress = 100
            video.status = VideoStatus.COMPLETED
        except JobFailure as exc:
            _fail(ctx, exc.code, exc.message, exc.recoverable)
        except Exception as exc:  # defensive: never leave a job stuck in "processing"
            logger.exception("job crashed", extra={"job_id": job.id})
            _fail(ctx, "internal_error", f"Unexpected processing error ({type(exc).__name__}). Please retry.")
        job.finished_at = _now()
        db.commit()
    finally:
        db.close()


def _fail(ctx: _JobContext, code: str, message: str, recoverable: bool = True) -> None:
    ctx.db.rollback()
    ctx.job.state = JobState.FAILED
    ctx.job.error_code = code
    ctx.job.error_message = message
    ctx.job.recoverable = recoverable
    # Keep "analyzed" content usable if only generation failed.
    ctx.video.status = VideoStatus.FAILED
    logger.info("job failed", extra={"job_id": ctx.job.id, "stage": ctx.job.stage})


def _analyze(ctx: _JobContext) -> None:
    video, storage = ctx.video, get_storage()
    tmp = Path(tempfile.mkdtemp(prefix="smag-job-"))
    try:
        ctx.stage("preprocessing", 5, VideoStatus.PROCESSING)
        src = tmp / ("source" + Path(video.storage_key).suffix)
        try:
            storage.download_to(video.storage_key, src)
        except StorageError as exc:
            raise JobFailure("storage_missing", "The uploaded video file is missing. Upload it again.", False) from exc

        try:
            media = vp.probe(src)
            vp.validate_media(media)
        except vp.MediaError as exc:
            raise JobFailure(exc.code, exc.message, recoverable=exc.code == "ffmpeg_timeout") from exc

        audio_path = None
        warnings: list[str] = []
        if media.has_audio:
            try:
                audio_path = vp.extract_audio(src, tmp / "audio.mp3")
            except vp.MediaError as exc:
                warnings.append(exc.message)

        ctx.stage("sampling_frames", 15)
        frames = vp.sample_frames(src, media.duration_seconds, tmp / "frames")
        prefix = video_prefix(video.owner_id, video.id)
        storage.delete_prefix(f"{prefix}/frames")
        frame_records = []
        for i, (path, ts) in enumerate(frames):
            key = f"{prefix}/frames/frame_{i:02d}.jpg"
            storage.put_file(key, path, "image/jpeg")
            frame_records.append({"index": i, "timestamp": ts, "key": key})
        if frames:
            thumb_src = frames[min(1, len(frames) - 1)][0]
            video.thumbnail_key = f"{prefix}/thumbnail.jpg"
            storage.put_file(video.thumbnail_key, thumb_src, "image/jpeg")

        ctx.stage("transcribing", 30)
        transcript = get_transcriber().transcribe(audio_path)

        ctx.stage("analyzing_visuals", 50)
        visual = get_visual_analyzer().analyze(frames)

        ctx.stage("building_brief", 65)
        brief = build_brief(media, transcript, visual, video_options(video))
        brief["warnings"] = warnings + brief["warnings"]

        analysis = video.analysis or VideoAnalysis(video_id=video.id, transcript_status="pending",
                                                   visual_status="pending", provider="")
        analysis.transcript = transcript.text if transcript.status == "completed" else None
        analysis.transcript_status = transcript.status
        analysis.transcript_language = transcript.language
        analysis.visual_status = visual.status
        analysis.visual_summary = visual.summary
        analysis.visual_observations = visual.observations
        analysis.on_screen_text = visual.on_screen_text
        analysis.frames = frame_records
        analysis.media_info = media.to_dict()
        analysis.content_brief = brief
        analysis.warnings = brief["warnings"]
        analysis.provider = get_transcriber().name
        if video.analysis is None:
            ctx.db.add(analysis)
        video.duration_seconds = media.duration_seconds
        video.width, video.height, video.has_audio = media.width, media.height, media.has_audio
        ctx.stage("analyzed", 70, VideoStatus.ANALYZED)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _generate(ctx: _JobContext) -> None:
    video, job = ctx.video, ctx.job
    ctx.db.refresh(video)
    if video.analysis is None:
        raise JobFailure("not_analyzed", "The video has not been analysed yet. Run analysis first.")
    brief = video.analysis.content_brief
    targets = [t for t in (job.payload or {}).get("targets", []) if t in TARGETS]
    if not targets:
        raise JobFailure("no_targets", "No platforms were selected.", recoverable=True)

    ctx.stage("generating", 75, VideoStatus.GENERATING)
    generator = get_generator()
    failures: list[str] = []
    existing = {(c.platform, c.format): c for c in video.contents}
    for n, key in enumerate(targets):
        target = TARGETS[key]
        try:
            content = generator.generate(brief, key)
        except GenerationError as exc:
            if exc.code == "insufficient_evidence":
                raise JobFailure(exc.code, exc.message, recoverable=True) from exc
            failures.append(f"{target.label}: {exc.message}")
            continue
        row = existing.get((target.platform, target.format))
        if row is None:
            row = GeneratedContent(
                video_id=video.id, platform=target.platform, format=target.format,
                output=content, provider=generator.name, version=1,
            )
            ctx.db.add(row)
        else:
            row.output = content
            row.edited_output = None
            row.provider = generator.name
            row.version += 1
        job.progress = 75 + int(25 * (n + 1) / len(targets))
        ctx.db.commit()

    if failures and len(failures) == len(targets):
        raise JobFailure("generation_failed", "Content generation failed. " + " ".join(failures))
    job.warnings = failures
