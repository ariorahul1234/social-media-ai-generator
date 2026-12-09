"""FastAPI application entry point.

Run locally:  uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import auth, history, jobs, meta, results, settings, stats, videos
from app.core.config import BACKEND_DIR, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.services.video_processor import ffmpeg_available
from app.workers import runner

logger = logging.getLogger(__name__)


def run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))
    command.upgrade(cfg, "head")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    s = get_settings()
    if s.is_sqlite:
        Path(s.database_url.split("///", 1)[-1]).parent.mkdir(parents=True, exist_ok=True)
    if s.db_auto_migrate:
        run_migrations()
    runner.recover_interrupted_jobs()
    if not ffmpeg_available():
        logger.warning("FFmpeg/ffprobe not found on PATH — uploads will be rejected until it is installed.")
    logger.info("API started", extra={"stage": f"provider={s.ai_provider} tasks={s.task_backend}"})
    yield
    runner.shutdown()


def create_app() -> FastAPI:
    s = get_settings()
    configure_logging(s.log_level)
    app = FastAPI(
        title="Social Media AI Generator API",
        version=__version__,
        description="Upload a video and generate editable, platform-specific social media drafts. "
        "This API never publishes to social platforms.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["Content-Disposition"],
    )
    register_error_handlers(app)
    app.include_router(meta.router)  # /health at the root for load balancers
    for r in (meta.router, auth.router, videos.router, jobs.router, results.router, history.router, settings.router, stats.router):
        app.include_router(r, prefix="/api/v1")
    return app


app = create_app()
