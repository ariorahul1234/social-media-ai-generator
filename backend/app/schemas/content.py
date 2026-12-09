"""Typed, validated output schemas for each platform/format.

Each platform has its own schema — fields that don't apply to a platform are
not forced into it. ``FIELD_SPECS`` describes the fields for the editor UI and
is served to the frontend by ``GET /api/v1/platforms``.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

# --------------------------------------------------------------------------- helpers


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = re.split(r"[,\n]", value)
    out: list[str] = []
    seen: set[str] = set()
    for item in value:
        if item is None:
            continue
        s = str(item).strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def normalize_hashtags(value: Any) -> list[str]:
    raw = value
    if isinstance(raw, str):
        # "a, b c" → ["a", "b c"] (comma-separated); "#a #b" → ["#a", "#b"] (space-separated)
        raw = re.split(r"[,\n]+", raw) if re.search(r"[,\n]", raw) else raw.split()
    out: list[str] = []
    seen: set[str] = set()
    for item in raw or []:
        tag = re.sub(r"[^\w]", "", str(item).strip().lstrip("#"), flags=re.UNICODE)
        if tag and tag.lower() not in seen:
            seen.add(tag.lower())
            out.append("#" + tag)
    return out


class _ContentBase(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    notes: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("notes", mode="before")
    @classmethod
    def _notes(cls, v: Any) -> list[str]:
        return _as_list(v)


def _list_validator(*fields: str):
    return field_validator(*fields, mode="before")(lambda cls, v: _as_list(v))


def _hashtag_validator(*fields: str):
    return field_validator(*fields, mode="before")(lambda cls, v: normalize_hashtags(v))


def _blank_to_none(*fields: str):
    def _fn(cls, v: Any) -> Any:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    return field_validator(*fields, mode="before")(_fn)


# --------------------------------------------------------------------------- schemas


class YouTubeContent(_ContentBase):
    title: str = Field(min_length=1, max_length=100)
    hook: str | None = Field(default=None, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    primary_keywords: list[str] = Field(default_factory=list, max_length=5)
    secondary_keywords: list[str] = Field(default_factory=list, max_length=12)
    tags: list[str] = Field(default_factory=list, max_length=30)
    hashtags: list[str] = Field(default_factory=list, max_length=15)
    call_to_action: str | None = Field(default=None, max_length=300)
    pinned_comment: str | None = Field(default=None, max_length=500)
    thumbnail_text: str | None = Field(default=None, max_length=50)

    v_lists = _list_validator("primary_keywords", "secondary_keywords", "tags")
    v_hashtags = _hashtag_validator("hashtags")
    v_blank = _blank_to_none("hook", "call_to_action", "pinned_comment", "thumbnail_text")

    @model_validator(mode="after")
    def _tag_budget(self) -> YouTubeContent:
        if sum(len(t) for t in self.tags) + max(0, len(self.tags) - 1) > 500:
            raise ValueError("YouTube tags must total 500 characters or fewer.")
        return self


class InstagramContent(_ContentBase):
    hook: str = Field(min_length=1, max_length=150)
    caption: str = Field(min_length=1, max_length=2200)
    hashtags: list[str] = Field(default_factory=list, max_length=30)
    call_to_action: str = Field(min_length=1, max_length=300)
    cover_text: str | None = Field(default=None, max_length=50)

    v_hashtags = _hashtag_validator("hashtags")
    v_blank = _blank_to_none("cover_text")


class TikTokContent(_ContentBase):
    hook: str = Field(min_length=1, max_length=150)
    caption: str = Field(min_length=1, max_length=2200)
    hashtags: list[str] = Field(default_factory=list, max_length=10)
    keywords: list[str] = Field(default_factory=list, max_length=12)
    call_to_action: str = Field(min_length=1, max_length=300)
    cover_text: str | None = Field(default=None, max_length=50)

    v_lists = _list_validator("keywords")
    v_hashtags = _hashtag_validator("hashtags")
    v_blank = _blank_to_none("cover_text")


class FacebookContent(_ContentBase):
    title: str = Field(min_length=1, max_length=255)
    caption: str = Field(min_length=1, max_length=5000)
    hashtags: list[str] = Field(default_factory=list, max_length=10)
    call_to_action: str = Field(min_length=1, max_length=300)

    v_hashtags = _hashtag_validator("hashtags")


# --------------------------------------------------------------------------- registry


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str
    kind: str  # "text" | "textarea" | "list" | "hashtags"
    required: bool
    max_length: int | None = None
    max_items: int | None = None
    help: str = ""


@dataclass(frozen=True)
class Target:
    key: str
    platform: str
    format: str
    label: str
    schema: type[_ContentBase]
    guidelines: str


TARGETS: dict[str, Target] = {
    t.key: t
    for t in [
        Target(
            "youtube:shorts", "youtube", "shorts", "YouTube Shorts", YouTubeContent,
            "Vertical video up to ~3 minutes. Title: punchy, under ~60 characters, main keyword early. "
            "Description: 1-3 short lines that summarise the video plus 3 relevant hashtags (#Shorts is "
            "optional). A strong first-second hook matters. Tags are a minor signal: 5-12 relevant terms.",
        ),
        Target(
            "youtube:long_form", "youtube", "long_form", "YouTube (long-form)", YouTubeContent,
            "Horizontal or standard long-form video. Title: clear and searchable, main keyword in the first "
            "half, ideally under 70 characters. Description: first 2 lines carry the value proposition (they "
            "show above the fold), then a short summary paragraph, then what viewers will learn as bullet "
            "points. Do NOT invent timestamps/chapters. 3-5 hashtags. Tags: 8-15 relevant terms. Suggest a "
            "pinned comment that invites discussion and short thumbnail text (2-5 words).",
        ),
        Target(
            "instagram:reels", "instagram", "reels", "Instagram Reels", InstagramContent,
            "Short vertical video. Hook: on-screen/opening line under ~10 words. Caption: conversational, "
            "first line must earn the 'more' tap, short paragraphs, can use a few emojis if tone allows, "
            "keywords naturally included (Instagram search reads captions). 3-8 specific hashtags, no "
            "generic spam tags. CTA: save/share/comment prompt. Cover text: 2-5 words.",
        ),
        Target(
            "tiktok:video", "tiktok", "video", "TikTok", TikTokContent,
            "Short vertical video. Hook: the first spoken/on-screen line, under ~8 words, creates curiosity. "
            "Caption: short (1-2 sentences) with search keywords people would type into TikTok search. "
            "3-6 hashtags mixing niche and broader topic tags. Keywords: phrases for TikTok search. "
            "CTA: comment/follow/duet prompt. Casual, native tone.",
        ),
        Target(
            "facebook:reels", "facebook", "reels", "Facebook Reels", FacebookContent,
            "Short vertical video shown to a broad audience. Title/opening line: clear and relatable. "
            "Caption: 1-3 short paragraphs, slightly more explanatory and community-oriented than TikTok, "
            "encourage conversation and sharing. 2-5 hashtags. CTA: share/comment/follow prompt.",
        ),
    ]
}

PLATFORM_LABELS = {
    "youtube": "YouTube",
    "instagram": "Instagram Reels",
    "tiktok": "TikTok",
    "facebook": "Facebook Reels",
}
YOUTUBE_FORMATS = {"shorts": "Shorts", "long_form": "Long-form"}

_FIELD_META: dict[str, tuple[str, str, str]] = {
    "title": ("Title", "text", "Main headline shown to viewers and search."),
    "hook": ("Opening hook", "text", "The first line/second that makes viewers stay."),
    "description": ("Description", "textarea", "Full video description."),
    "caption": ("Caption", "textarea", "Post caption."),
    "primary_keywords": ("Primary keywords", "list", "Main search phrases for this video."),
    "secondary_keywords": ("Secondary keywords", "list", "Related supporting phrases."),
    "keywords": ("Search keywords", "list", "Phrases people may search for."),
    "tags": ("Tags", "list", "YouTube tags (500 characters total)."),
    "hashtags": ("Hashtags", "hashtags", "Relevant hashtags."),
    "call_to_action": ("Call to action", "text", "What viewers should do next."),
    "pinned_comment": ("Pinned comment", "textarea", "Optional comment to pin under the video."),
    "thumbnail_text": ("Thumbnail text", "text", "Short text for the thumbnail."),
    "cover_text": ("Cover text", "text", "Short text for the Reel/video cover."),
    "notes": ("Notes", "list", "Generator notes and limitations (not for posting)."),
}

_FIELD_ORDER = [
    "title", "hook", "description", "caption", "primary_keywords", "secondary_keywords", "keywords",
    "tags", "hashtags", "call_to_action", "pinned_comment", "thumbnail_text", "cover_text", "notes",
]


def field_specs(schema: type[_ContentBase]) -> list[FieldSpec]:
    specs: list[FieldSpec] = []
    for name in _FIELD_ORDER:
        if name not in schema.model_fields:
            continue
        info = schema.model_fields[name]
        label, kind, help_text = _FIELD_META[name]
        max_len = max_items = None
        for meta in info.metadata:
            ml = getattr(meta, "max_length", None)
            if ml is not None:
                if kind in ("list", "hashtags"):
                    max_items = ml
                else:
                    max_len = ml
        specs.append(FieldSpec(name, label, kind, info.is_required(), max_len, max_items, help_text))
    return specs


def targets_catalog() -> list[dict[str, Any]]:
    return [
        {
            "key": t.key,
            "platform": t.platform,
            "format": t.format,
            "label": t.label,
            "fields": [asdict(f) for f in field_specs(t.schema)],
        }
        for t in TARGETS.values()
    ]


def targets_for(platforms: list[str], youtube_formats: list[str]) -> list[str]:
    keys: list[str] = []
    for p in platforms:
        if p == "youtube":
            for f in youtube_formats or ["shorts"]:
                keys.append(f"youtube:{f}")
        else:
            match = next((t.key for t in TARGETS.values() if t.platform == p), None)
            if match:
                keys.append(match)
    return [k for k in dict.fromkeys(keys) if k in TARGETS]


# --------------------------------------------------------------------------- validation


class ContentValidationError(Exception):
    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__("Content failed validation.")
        self.errors = errors


def validate_content(target_key: str, data: dict[str, Any]) -> dict[str, Any]:
    """Normalise and strictly validate content. Raises ContentValidationError."""
    schema = TARGETS[target_key].schema
    try:
        return schema.model_validate(data).model_dump()
    except ValidationError as exc:
        raise ContentValidationError(
            [{"field": ".".join(str(p) for p in e["loc"]) or "content", "message": e["msg"]} for e in exc.errors()]
        ) from exc


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut[int(limit * 0.6):]:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,.;:-") + "…"


def force_fit(target_key: str, data: dict[str, Any]) -> dict[str, Any]:
    """Last-resort repair: trim over-long fields so the content validates. Adds a note."""
    schema = TARGETS[target_key].schema
    fixed = dict(data)
    changed: list[str] = []
    for spec in field_specs(schema):
        value = fixed.get(spec.name)
        if spec.kind in ("list", "hashtags"):
            items = normalize_hashtags(value) if spec.kind == "hashtags" else _as_list(value)
            if spec.max_items and len(items) > spec.max_items:
                items = items[: spec.max_items]
                changed.append(spec.label)
            fixed[spec.name] = items
        elif isinstance(value, str) and spec.max_length and len(value) > spec.max_length:
            fixed[spec.name] = _truncate(value, spec.max_length)
            changed.append(spec.label)
    if "tags" in schema.model_fields:
        tags = list(fixed.get("tags") or [])
        while tags and sum(len(t) for t in tags) + len(tags) - 1 > 500:
            tags.pop()
            if "Tags" not in changed:
                changed.append("Tags")
        fixed["tags"] = tags
    if changed:
        notes = _as_list(fixed.get("notes"))
        notes.append("Automatically shortened to fit platform limits: " + ", ".join(changed) + ".")
        fixed["notes"] = notes[-10:]
    return validate_content(target_key, fixed)
