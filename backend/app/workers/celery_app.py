"""Celery application (used when TASK_BACKEND=celery).

Start a worker with::

    celery -A app.workers.celery_app worker --loglevel=INFO --concurrency=2
"""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings
from app.core.logging import configure_logging

_settings = get_settings()
configure_logging(_settings.log_level)

celery_app = Celery("smag", broker=_settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # re-deliver if a worker dies mid-job; run_job is idempotent
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_time_limit=60 * 30,
    task_soft_time_limit=60 * 25,
    broker_connection_retry_on_startup=True,
    task_ignore_result=True,
)


@celery_app.task(name="smag.run_job")
def run_job_task(job_id: str) -> None:
    from app.services.pipeline import run_job

    run_job(job_id)


app = celery_app
