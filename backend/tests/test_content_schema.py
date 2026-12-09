"""Unit tests for platform schemas, normalisation, repair and the content brief."""

from __future__ import annotations

import pytest

from app.schemas.content import (
    ContentValidationError,
    force_fit,
    normalize_hashtags,
    targets_for,
    validate_content,
)
from app.services.content_brief import build_brief, extract_keywords
from app.services.platform_generator import GenerationError, MockGenerator
from app.services.transcription import TranscriptResult
from app.services.video_processor import MediaInfo, frame_timestamps
from app.services.visual_analysis import VisualResult


def test_hashtag_normalisation():
    assert normalize_hashtags(["#Travel", "travel", "  #Food Tips ", "", "#"]) == ["#Travel", "#FoodTips"]
    assert normalize_hashtags("#a #b c") == ["#a", "#b", "#c"]
    assert normalize_hashtags("a, b c") == ["#a", "#bc"]


def test_validate_instagram_ok_and_errors():
    good = validate_content("instagram:reels", {
        "hook": "Hook", "caption": "Caption", "hashtags": "one two", "call_to_action": "Save it",
        "cover_text": "  ", "unexpected": "ignored",
    })
    assert good["hashtags"] == ["#one", "#two"]
    assert good["cover_text"] is None
    assert "unexpected" not in good

    with pytest.raises(ContentValidationError) as exc:
        validate_content("instagram:reels", {"hook": "", "caption": "c" * 2300, "call_to_action": "x"})
    fields = {e["field"] for e in exc.value.errors}
    assert {"hook", "caption"} <= fields


def test_youtube_tag_budget_and_force_fit():
    data = {"title": "T" * 140, "description": "D", "tags": [f"tag number {i:02d} long" for i in range(30)]}
    with pytest.raises(ContentValidationError):
        validate_content("youtube:long_form", data)
    fixed = force_fit("youtube:long_form", data)
    assert len(fixed["title"]) <= 100
    assert sum(len(t) for t in fixed["tags"]) + len(fixed["tags"]) - 1 <= 500
    assert any("shortened" in n for n in fixed["notes"])


def test_targets_for():
    assert targets_for(["youtube", "tiktok"], ["shorts", "long_form"]) == [
        "youtube:shorts", "youtube:long_form", "tiktok:video"]
    assert targets_for(["youtube"], []) == ["youtube:shorts"]


def test_frame_timestamps_are_bounded():
    ts = frame_timestamps(10, 4)
    assert ts == [1.25, 3.75, 6.25, 8.75]
    assert frame_timestamps(0, 4) == []


MEDIA = MediaInfo(30.0, 1080, 1920, True, True, "h264", "aac", "mp4")


def test_brief_records_missing_evidence():
    brief = build_brief(
        MEDIA,
        TranscriptResult(status="failed", error="Transcription failed: timeout"),
        VisualResult(status="unavailable", error="Visual off"),
        {"topic": None, "context": None, "language": "auto"},
    )
    assert brief["evidence_level"] == "none"
    assert brief["transcript"] is None and brief["visual_observations"] == []
    assert "Transcription failed: timeout" in brief["warnings"]
    assert brief["media"]["orientation"] == "vertical"


def test_brief_uses_real_evidence():
    brief = build_brief(
        MEDIA,
        TranscriptResult(status="completed", text="Kayaking kayaking on the lake with friends.", language="en"),
        VisualResult(status="completed", summary="A kayak on a calm lake.", on_screen_text=["Lake Day"]),
        {"topic": "Kayaking trip", "language": "French"},
    )
    assert brief["evidence_level"] == "video"
    assert brief["output_language"] == "French"
    assert brief["visual_summary"] == "A kayak on a calm lake."
    assert "kayaking" in brief["video_keywords"]


def test_extract_keywords_skips_stopwords():
    kws = extract_keywords(["the the and recipe recipe pasta pasta pasta"])
    assert kws[:2] == ["pasta", "recipe"]


def test_mock_generator_refuses_without_evidence_and_is_distinct():
    gen = MockGenerator()
    with pytest.raises(GenerationError):
        gen.generate({"evidence_level": "none"}, "tiktok:video")
    brief = {"evidence_level": "user_context_only", "user_context": {"topic": "Bike repair"},
             "video_keywords": [], "output_language": "English"}
    outputs = {k: gen.generate(brief, k) for k in
               ["youtube:shorts", "youtube:long_form", "instagram:reels", "tiktok:video", "facebook:reels"]}
    for key, out in outputs.items():
        validate_content(key, out)
    assert outputs["youtube:shorts"]["title"] != outputs["youtube:long_form"]["title"]
    assert outputs["instagram:reels"]["hook"] != outputs["tiktok:video"]["hook"]
