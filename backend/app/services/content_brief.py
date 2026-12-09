"""Combine real evidence (transcript, visual observations, metadata) with optional
user context into a structured content brief.

The brief records exactly which evidence is available, so the generator — and
the user — can see what the drafts are based on. Nothing here invents content.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from app.core.config import get_settings
from app.services.transcription import TranscriptResult
from app.services.video_processor import MediaInfo
from app.services.visual_analysis import VisualResult

STOPWORDS = set(
    """a about above after again against all am an and any are aren't as at be because been before being
    below between both but by can can't cannot could couldn't did didn't do does doesn't doing don't down
    during each few for from further get gets got had hadn't has hasn't have haven't having he he'd he'll
    he's her here here's hers herself him himself his how how's i i'd i'll i'm i've if in into is isn't it
    it's its itself just let's like me more most mustn't my myself no nor not now of off on once only or
    other ought our ours ourselves out over own really same shan't she she'd she'll she's should shouldn't
    so some such than that that's the their theirs them themselves then there there's these they they'd
    they'll they're they've this those through to too under until up us very was wasn't we we'd we'll
    we're we've were weren't what what's when when's where where's which while who who's whom why why's
    will with won't would wouldn't you you'd you'll you're you've your yours yourself yourselves also
    going gonna yeah okay ok um uh actually right thing things know want one two make made see look
    lot well something way today video guys hey hi hello thanks thank much even still back new go
    appears visible shown frame image screen person people tips tip better best easy quick ways guide
    simple great good top""".split()
)

TOPIC_CONFLICT_MIN_WORDS = 30


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9'+-]{2,}", text.lower()) if w not in STOPWORDS]


def extract_keywords(texts: list[str], limit: int = 15) -> list[str]:
    counts: Counter[str] = Counter()
    for t in texts:
        if t:
            counts.update(tokenize(t))
    # Prefer terms that appear more than once; fall back to any terms.
    common = [w for w, c in counts.most_common(limit * 2) if c > 1] or [w for w, _ in counts.most_common()]
    return common[:limit]


def build_brief(
    media: MediaInfo,
    transcript: TranscriptResult,
    visual: VisualResult,
    options: dict[str, Any],
) -> dict[str, Any]:
    s = get_settings()
    warnings: list[str] = []

    transcript_text = transcript.text if transcript.status == "completed" else None
    transcript_available = bool(transcript_text)
    if transcript_text and len(transcript_text) > s.transcript_max_chars:
        transcript_text = transcript_text[: s.transcript_max_chars]
        warnings.append(
            f"The transcript is long; only the first {s.transcript_max_chars:,} characters were used."
        )
    if not transcript_available:
        warnings.append(_transcript_warning(transcript))

    visual_available = visual.status == "completed" and bool(visual.summary)
    if not visual_available:
        warnings.append(visual.error or "Visual analysis is not available.")

    topic = (options.get("topic") or "").strip()
    context = (options.get("context") or "").strip()
    user_context_provided = bool(topic or context)

    evidence_texts = [transcript_text or "", visual.summary or "", " ".join(visual.on_screen_text)]
    evidence_texts += [o.get("description", "") for o in visual.observations]
    video_keywords = extract_keywords(evidence_texts)

    # Optional context must not silently override contradictory video evidence.
    evidence_blob = " ".join(evidence_texts).lower()
    evidence_words = len(evidence_blob.split())
    if topic and evidence_words >= TOPIC_CONFLICT_MIN_WORDS:
        topic_terms = tokenize(topic)
        if topic_terms and not any(term in evidence_blob for term in topic_terms):
            warnings.append(
                f'Your topic "{topic}" was not found in the transcript or visual analysis. '
                "Check that it matches the video; drafts prioritise what the video actually shows and says."
            )

    if transcript_available or visual_available:
        evidence_level = "video"
    elif user_context_provided:
        evidence_level = "user_context_only"
        warnings.append(
            "No audio or visual content could be analysed, so drafts are based only on your topic/context "
            "and basic video metadata. Review them carefully."
        )
    else:
        evidence_level = "none"

    language = (options.get("language") or "auto").strip()
    output_language = language if language and language.lower() != "auto" else (transcript.language or "English")

    return {
        "evidence_level": evidence_level,
        "evidence": {
            "transcript": transcript.status,
            "visual": visual.status,
            "user_context_provided": user_context_provided,
        },
        "media": {
            "duration_seconds": media.duration_seconds,
            "orientation": media.orientation,
            "resolution": f"{media.width}x{media.height}" if media.width and media.height else None,
            "has_audio": media.has_audio,
        },
        "transcript": transcript_text,
        "transcript_language": transcript.language,
        "visual_summary": visual.summary if visual_available else None,
        "visual_observations": visual.observations if visual_available else [],
        "on_screen_text": visual.on_screen_text if visual_available else [],
        "video_keywords": video_keywords,
        "user_context": {
            "topic": topic or None,
            "audience": (options.get("audience") or "").strip() or None,
            "tone": (options.get("tone") or "").strip() or None,
            "context": context or None,
        },
        "output_language": output_language,
        "warnings": [w for w in warnings if w],
    }


def _transcript_warning(t: TranscriptResult) -> str:
    if t.status == "no_audio":
        return "The video has no audio track, so there is no transcript."
    if t.status == "no_speech":
        return "No speech was detected in the audio, so there is no transcript."
    return t.error or "Speech transcription is not available."
