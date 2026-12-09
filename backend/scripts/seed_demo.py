"""Create a local demo account (development only).

Usage (from backend/):  python -m scripts.seed_demo
Credentials: demo@example.com / demo-password-123  (override with DEMO_EMAIL / DEMO_PASSWORD)
"""

from __future__ import annotations

import os
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db import SessionLocal
from app.main import run_migrations
from app.models import User, UserSettings


def main() -> int:
    if get_settings().app_env == "production":
        print("Refusing to create a demo account in production.")
        return 1
    run_migrations()
    email = os.environ.get("DEMO_EMAIL", "demo@example.com").lower()
    password = os.environ.get("DEMO_PASSWORD", "demo-password-123")
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            print(f"Demo user {email} already exists.")
            return 0
        user = User(email=email, password_hash=hash_password(password))
        user.settings = UserSettings(
            default_language="auto", default_tone="friendly", default_audience="",
            default_platforms=["youtube", "instagram", "tiktok", "facebook"], default_youtube_formats=["shorts"],
        )
        db.add(user)
        db.commit()
    print(f"Created demo user {email}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
