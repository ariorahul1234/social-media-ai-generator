from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import enforce_daily_quota, get_current_user, owned_result
from app.api.serializers import result_out
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.db import get_db
from app.models import GenerationJob, JobState, User
from app.schemas.api import RegenerateIn, ResultOut, ResultPatchIn
from app.schemas.content import TARGETS, ContentValidationError, field_specs, validate_content
from app.services.platform_generator import GenerationError, get_generator

router = APIRouter(prefix="/results", tags=["results"])


def _effective(row) -> dict:
    return dict(row.edited_output if row.edited_output is not None else row.output)


@router.patch("/{result_id}", response_model=ResultOut)
def edit_result(
    result_id: str, body: ResultPatchIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ResultOut:
    """Save user edits. Fields are validated against the platform schema."""
    row = owned_result(db, user, result_id)
    key = f"{row.platform}:{row.format}"
    allowed = {s.name for s in field_specs(TARGETS[key].schema)}
    unknown = sorted(set(body.fields) - allowed)
    if unknown:
        raise AppError("validation_error", f"Unknown field(s) for this platform: {', '.join(unknown)}", 422)
    merged = {**_effective(row), **body.fields}
    try:
        row.edited_output = validate_content(key, merged)
    except ContentValidationError as exc:
        raise AppError("validation_error", "Some fields are invalid.", 422, exc.errors) from exc
    row.version += 1
    db.commit()
    db.refresh(row)
    return result_out(row)


@router.post("/{result_id}/revert", response_model=ResultOut)
def revert_result(result_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ResultOut:
    """Discard edits and go back to the last generated version."""
    row = owned_result(db, user, result_id)
    if row.edited_output is not None:
        row.edited_output = None
        row.version += 1
        db.commit()
        db.refresh(row)
    return result_out(row)


@router.post("/{result_id}/regenerate", response_model=ResultOut)
def regenerate_result(
    result_id: str,
    body: RegenerateIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResultOut:
    """Regenerate a whole platform draft, or one field (keeping all other fields and edits).

    Runs synchronously — a single text-model call, typically a few seconds.
    """
    body = body or RegenerateIn()
    row = owned_result(db, user, result_id)
    video = row.video
    if any(j.state in (JobState.QUEUED, JobState.PROCESSING) for j in video.jobs):
        raise AppError("job_in_progress", "Wait for processing to finish first.", 409)
    if video.analysis is None:
        raise AppError("not_analyzed", "This video has no saved analysis.", 409)
    key = f"{row.platform}:{row.format}"
    specs = {s.name: s for s in field_specs(TARGETS[key].schema)}
    if body.field is not None and (body.field not in specs or body.field == "notes"):
        raise AppError("validation_error", f"'{body.field}' is not a regenerable field for this platform.", 422)

    limiter.check(f"ai:{user.id}", get_settings().rate_limit_ai_per_hour, 3600)
    enforce_daily_quota(db, user)
    now = datetime.now(UTC)
    audit = GenerationJob(
        video_id=video.id, owner_id=user.id, job_type="regenerate", state=JobState.PROCESSING,
        stage="generating", progress=0, payload={"targets": [key], "field": body.field}, started_at=now,
    )
    db.add(audit)
    db.commit()

    generator = get_generator()
    brief = video.analysis.content_brief
    try:
        if body.field is None:
            row.output = generator.generate(brief, key, body.instructions)
            row.edited_output = None
            row.provider = generator.name
        else:
            current = _effective(row)
            value = generator.regenerate_field(brief, key, current, body.field, body.instructions)
            try:
                row.edited_output = validate_content(key, {**current, body.field: value})
            except ContentValidationError as exc:
                raise GenerationError("invalid_ai_output", "The new value did not pass validation.") from exc
    except GenerationError as exc:
        audit.state, audit.error_code, audit.error_message = JobState.FAILED, exc.code, exc.message
        audit.finished_at = datetime.now(UTC)
        db.commit()
        status = 422 if exc.code in ("insufficient_evidence", "field_not_regenerable") else 502
        raise AppError(exc.code, exc.message, status) from exc
    row.version += 1
    audit.state, audit.progress, audit.stage, audit.finished_at = JobState.COMPLETED, 100, "done", datetime.now(UTC)
    db.commit()
    db.refresh(row)
    return result_out(row)
