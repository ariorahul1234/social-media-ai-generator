from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.serializers import history_item
from app.db import get_db
from app.models import User, Video
from app.schemas.api import Page

router = APIRouter(tags=["history"])


@router.get("/history", response_model=Page)
def history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, max_length=100, description="Filter by filename or topic"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Page:
    stmt = select(Video).where(Video.owner_id == user.id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(Video.original_filename).like(like) | func.lower(Video.topic).like(like))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Video.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return Page(items=[history_item(v) for v in rows], page=page, page_size=page_size, total=total)
