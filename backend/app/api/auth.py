from __future__ import annotations

import re

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.serializers import user_out
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models import User, UserSettings
from app.schemas.api import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    limiter.check(f"auth:{_client_key(request)}", get_settings().rate_limit_auth_per_minute, 60)
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError("email_taken", "An account with this email already exists.", 409)
    user = User(email=email, password_hash=hash_password(body.password))
    user.settings = UserSettings()
    db.add(user)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id), user=user_out(user))


def _demo_email(raw: str) -> str:
    """Turn any typed name into an email-shaped account id, e.g. 'Aritra' → 'aritra@demo.local'."""
    raw = raw.strip().lower()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", raw):
        return raw
    slug = re.sub(r"[^a-z0-9._-]+", "-", raw).strip("-.") or "demo"
    return f"{slug[:60]}@demo.local"


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    settings = get_settings()
    limiter.check(f"auth:{_client_key(request)}", settings.rate_limit_auth_per_minute, 60)

    if settings.demo_login_enabled:
        # DEMO MODE (local development only): any email + any password signs in.
        email = _demo_email(body.email)
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, password_hash=hash_password(body.password))
            user.settings = UserSettings()
            db.add(user)
            db.commit()
        return TokenOut(access_token=create_access_token(user.id), user=user_out(user))

    try:
        email = validate_email(body.email, check_deliverability=False).normalized.lower()
    except EmailNotValidError as exc:
        raise AppError("invalid_credentials", "Incorrect email or password.", 401) from exc
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(body.password, user.password_hash):
        raise AppError("invalid_credentials", "Incorrect email or password.", 401)
    return TokenOut(access_token=create_access_token(user.id), user=user_out(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return user_out(user)
