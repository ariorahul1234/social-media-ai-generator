"""Request/response schemas for the HTTP API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

PLATFORMS = ("youtube", "instagram", "tiktok", "facebook")
YT_FORMATS = ("shorts", "long_form")


def clean_platforms(v: list[str]) -> list[str]:
    v = list(dict.fromkeys(p.strip().lower() for p in v if p.strip()))
    bad = [p for p in v if p not in PLATFORMS]
    if bad:
        raise ValueError(f"Unsupported platform(s): {', '.join(bad)}")
    if not v:
        raise ValueError("Select at least one platform.")
    return v


def clean_formats(v: list[str]) -> list[str]:
    v = list(dict.fromkeys(f.strip().lower() for f in v if f.strip()))
    bad = [f for f in v if f not in YT_FORMATS]
    if bad:
        raise ValueError(f"Unsupported YouTube format(s): {', '.join(bad)}")
    return v or ["shorts"]


# ---------------------------------------------------------------- auth
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    # Plain string so demo mode can accept any name; validated as an email outside demo mode.
    email: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


# ---------------------------------------------------------------- options
class GenerationOptions(BaseModel):
    topic: str | None = Field(default=None, max_length=300)
    audience: str | None = Field(default=None, max_length=300)
    language: str = Field(default="auto", max_length=40)
    tone: str | None = Field(default=None, max_length=60)
    context: str | None = Field(default=None, max_length=2000)
    platforms: list[str] = Field(default_factory=lambda: list(PLATFORMS))
    youtube_formats: list[str] = Field(default_factory=lambda: ["shorts"])

    @field_validator("platforms")
    @classmethod
    def check_platforms(cls, v: list[str]) -> list[str]:
        return clean_platforms(v)

    @field_validator("youtube_formats")
    @classmethod
    def check_formats(cls, v: list[str]) -> list[str]:
        return clean_formats(v)

    @field_validator("topic", "audience", "tone", "context")
    @classmethod
    def blank_to_none(cls, v: str | None) -> str | None:
        return v.strip() or None if isinstance(v, str) else v


class AnalyzeIn(BaseModel):
    options: GenerationOptions | None = None


class GenerateIn(BaseModel):
    platforms: list[str]
    youtube_formats: list[str] = Field(default_factory=lambda: ["shorts"])

    @field_validator("platforms")
    @classmethod
    def check_platforms(cls, v: list[str]) -> list[str]:
        return clean_platforms(v)

    @field_validator("youtube_formats")
    @classmethod
    def check_formats(cls, v: list[str]) -> list[str]:
        return clean_formats(v)


# ---------------------------------------------------------------- jobs / videos
class JobOut(BaseModel):
    id: str
    video_id: str
    job_type: str
    state: str
    stage: str | None
    progress: int
    targets: list[str]
    warnings: list[str]
    error_code: str | None
    error_message: str | None
    recoverable: bool
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class FrameOut(BaseModel):
    index: int
    timestamp: float


class AnalysisOut(BaseModel):
    transcript_status: str
    transcript: str | None
    transcript_language: str | None
    visual_status: str
    visual_summary: str | None
    visual_observations: list[dict[str, Any]]
    on_screen_text: list[str]
    frames: list[FrameOut]
    media_info: dict[str, Any]
    content_brief: dict[str, Any]
    warnings: list[str]
    provider: str
    updated_at: datetime


class VideoOut(BaseModel):
    id: str
    original_filename: str
    mime_type: str
    size_bytes: int
    duration_seconds: float | None
    width: int | None
    height: int | None
    has_audio: bool
    status: str
    has_thumbnail: bool
    options: GenerationOptions
    created_at: datetime
    updated_at: datetime
    latest_job: JobOut | None = None
    analysis: AnalysisOut | None = None


class ResultOut(BaseModel):
    id: str
    video_id: str
    target: str
    platform: str
    format: str
    label: str
    content: dict[str, Any]
    original: dict[str, Any]
    is_edited: bool
    version: int
    provider: str
    created_at: datetime
    updated_at: datetime


class ResultPatchIn(BaseModel):
    fields: dict[str, Any] = Field(min_length=1)


class RegenerateIn(BaseModel):
    field: str | None = Field(default=None, max_length=40)
    instructions: str | None = Field(default=None, max_length=500)


class HistoryItem(BaseModel):
    id: str
    original_filename: str
    status: str
    topic: str | None
    duration_seconds: float | None
    targets: list[str]
    result_count: int
    has_thumbnail: bool
    created_at: datetime


class Page(BaseModel):
    items: list[HistoryItem]
    page: int
    page_size: int
    total: int


class SettingsIn(BaseModel):
    default_language: str = Field(default="auto", max_length=40)
    default_tone: str = Field(default="friendly", max_length=60)
    default_audience: str = Field(default="", max_length=300)
    default_platforms: list[str] = Field(default_factory=lambda: list(PLATFORMS))
    default_youtube_formats: list[str] = Field(default_factory=lambda: ["shorts"])

    @field_validator("default_platforms")
    @classmethod
    def check_platforms(cls, v: list[str]) -> list[str]:
        return clean_platforms(v)

    @field_validator("default_youtube_formats")
    @classmethod
    def check_formats(cls, v: list[str]) -> list[str]:
        return clean_formats(v)


class SettingsOut(SettingsIn):
    pass


class ActivityItem(BaseModel):
    job_id: str
    video_id: str
    video_title: str
    job_type: str
    state: str
    error_code: str | None
    target_count: int
    field: str | None
    at: datetime


class StatsOut(BaseModel):
    total_videos: int
    completed_videos: int
    failed_videos: int
    success_rate: int | None
    total_drafts: int
    edited_drafts: int
    jobs_last_24h: int
    daily_job_quota: int
    days: list[str]
    videos_per_day: list[int]
    drafts_per_day: list[int]
    jobs_per_day: list[int]
    activity: list[ActivityItem]


class UsageOut(BaseModel):
    jobs_last_24h: int
    daily_job_quota: int
    max_upload_mb: int
    max_duration_seconds: int
    ai_provider: str
