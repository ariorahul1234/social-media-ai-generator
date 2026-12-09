"""Dispatch background jobs to the configured backend.

* ``celery`` – Redis-backed Celery queue (production, multiple instances)
* ``thread`` – in-process ThreadPoolExecutor (local development, single instance).
  Jobs left unfinished by a restart are marked failed+recoverable at startup.
* ``sync``   – run inline (automated tests)
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from sqlalchemy import select

from app import db as db_module
from app.core.config import get_settings
from app.models import GenerationJob, JobState, Video, VideoStatus

logger = logging.getLogger(__name__)
_executor: ThreadPoolExecutor | None = None


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=max(1, get_settings().worker_concurrency), thread_name_prefix="smag-worker"
        )
    return _executor


def dispatch(job_id: str) -> None:
    backend = get_settings().task_backend
    from app.services.pipeline import run_job

    if backend == "celery":
        from app.workers.celery_app import run_job_task

        run_job_task.delay(job_id)
    elif backend == "thread":
        _get_executor().submit(run_job, job_id)
    else:
        run_job(job_id)


def shutdown() -> None:
    global _executor
    if _executor is not None:
        _executor.shutdown(wait=False, cancel_futures=True)
        _executor = None


def recover_interrupted_jobs() -> int:
    """With the in-process backend, unfinished jobs cannot survive a restart."""
    if get_settings().task_backend != "thread":
        return 0
    db = db_module.SessionLocal()
    try:
        jobs = db.scalars(
            select(GenerationJob).where(GenerationJob.state.in_([JobState.QUEUED, JobState.PROCESSING]))
        ).all()
        for job in jobs:
            job.state = JobState.FAILED
            job.error_code = "interrupted"
            job.error_message = "Processing was interrupted because the server restarted. Click Retry."
            job.recoverable = True
            job.finished_at = datetime.now(UTC)
            video = db.get(Video, job.video_id)
            if video is not None:
                video.status = VideoStatus.FAILED
        db.commit()
        if jobs:
            logger.info("marked %d interrupted jobs as failed", len(jobs))
        return len(jobs)
    finally:
        db.close()
