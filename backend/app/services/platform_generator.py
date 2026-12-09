"""Platform-specific content generation.

``OpenAIGenerator`` uses one prompt per platform/format and validates the
structured output against the platform schema, with one repair round-trip and
a final trim-to-fit fallback.

``MockGenerator`` is the local-development fallback used when no API key is
configured. It builds clearly-labelled template drafts from the evidence that
actually exists (user topic/context, transcript keywords if any, metadata). It
never claims to have seen or heard the video.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any

from app.core.config import get_settings
from app.schemas.content import (
    TARGETS,
    ContentValidationError,
    field_specs,
    force_fit,
    validate_content,
)
from app.services.ai_client import AIProviderError, chat_json
from app.services.content_brief import tokenize


class GenerationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ContentGenerator(ABC):
    name = "base"

    @abstractmethod
    def generate(self, brief: dict[str, Any], target_key: str, instructions: str | None = None) -> dict[str, Any]:
        """Return validated content for one target."""

    @abstractmethod
    def regenerate_field(
        self,
        brief: dict[str, Any],
        target_key: str,
        current: dict[str, Any],
        field: str,
        instructions: str | None = None,
    ) -> Any:
        """Return a new value for a single field."""


def ensure_evidence(brief: dict[str, Any]) -> None:
    if brief.get("evidence_level") == "none":
        raise GenerationError(
            "insufficient_evidence",
            "Neither speech nor visuals could be analysed and no topic/context was provided, so there is "
            "nothing reliable to write about. Add a topic or context and retry.",
        )


# --------------------------------------------------------------------------- OpenAI


SYSTEM_PROMPT = """You are an expert social-media copywriter and SEO editor. You write DRAFT metadata that a
human will review before posting manually.

Hard rules:
1. Base everything on the CONTENT BRIEF. The video's transcript and visual observations are the primary
   source of truth. User-provided topic/context helps disambiguate but must not contradict the video.
2. Never invent facts, names, numbers, places, products, quotes, results or events that are not in the brief.
   If the brief has little evidence, write accurate but more general copy and add a short note saying so.
3. Never promise or imply guaranteed views, virality, rankings, reach, income or results.
4. Write in the requested output language. Match the requested tone and audience when provided.
5. Hashtags must be relevant and specific; no misleading or trending-but-unrelated tags.
6. Follow the platform guidelines and the JSON schema exactly. Return ONLY a JSON object.
7. Use "notes" (array of short strings) only for caveats the user should know, e.g. missing evidence.
"""


def _brief_for_prompt(brief: dict[str, Any]) -> str:
    keep = {k: v for k, v in brief.items() if k != "warnings"}
    return json.dumps(keep, ensure_ascii=False, indent=1)


class OpenAIGenerator(ContentGenerator):  # pragma: no cover - requires network credentials
    name = "openai"

    def _call(self, system: str, user: str) -> dict[str, Any]:
        try:
            return chat_json(get_settings().openai_text_model, system, user, temperature=0.7)
        except AIProviderError as exc:
            raise GenerationError(exc.code, exc.message) from exc

    def generate(self, brief: dict[str, Any], target_key: str, instructions: str | None = None) -> dict[str, Any]:
        ensure_evidence(brief)
        target = TARGETS[target_key]
        schema = json.dumps(target.schema.model_json_schema(), ensure_ascii=False)
        user = (
            f"PLATFORM: {target.label}\nPLATFORM GUIDELINES: {target.guidelines}\n\n"
            f"OUTPUT JSON SCHEMA:\n{schema}\n\n"
            f"CONTENT BRIEF:\n{_brief_for_prompt(brief)}\n"
        )
        if instructions:
            user += f"\nEXTRA USER INSTRUCTIONS (follow unless they conflict with the hard rules): {instructions}\n"
        raw = self._call(SYSTEM_PROMPT, user)
        try:
            return validate_content(target_key, raw)
        except ContentValidationError as exc:
            repair = (
                user
                + "\nYour previous JSON failed validation with these errors:\n"
                + json.dumps(exc.errors, ensure_ascii=False)
                + "\nPrevious JSON:\n"
                + json.dumps(raw, ensure_ascii=False)
                + "\nReturn corrected JSON only."
            )
            raw2 = self._call(SYSTEM_PROMPT, repair)
            try:
                return validate_content(target_key, raw2)
            except ContentValidationError:
                try:
                    return force_fit(target_key, raw2)
                except ContentValidationError as final:
                    raise GenerationError(
                        "invalid_ai_output", f"The AI output for {target.label} could not be validated."
                    ) from final

    def regenerate_field(self, brief, target_key, current, field, instructions=None):
        ensure_evidence(brief)
        target = TARGETS[target_key]
        spec = next(s for s in field_specs(target.schema) if s.name == field)
        shape = "an array of strings" if spec.kind in ("list", "hashtags") else "a string"
        limit = f"max {spec.max_items} items" if spec.max_items else f"max {spec.max_length} characters"
        user = (
            f"PLATFORM: {target.label}\nPLATFORM GUIDELINES: {target.guidelines}\n\n"
            f"CONTENT BRIEF:\n{_brief_for_prompt(brief)}\n\n"
            f"CURRENT DRAFT:\n{json.dumps(current, ensure_ascii=False)}\n\n"
            f"Rewrite ONLY the field '{field}' ({spec.label}). Offer a fresh alternative that is consistent "
            f"with the rest of the draft. It must be {shape} ({limit}).\n"
        )
        if instructions:
            user += f"EXTRA USER INSTRUCTIONS: {instructions}\n"
        user += 'Return JSON: {"value": ...}'
        raw = self._call(SYSTEM_PROMPT, user)
        if "value" not in raw:
            raise GenerationError("invalid_ai_output", "The AI did not return a value for the field.")
        return raw["value"]


# --------------------------------------------------------------------------- Mock

MOCK_NOTE = (
    "MOCK MODE: template draft built from your topic/context and basic video metadata. "
    "It was not written by an AI model. Configure OPENAI_API_KEY for real video analysis."
)


def _title_case(text: str) -> str:
    return " ".join(w if w.isupper() else w[:1].upper() + w[1:] for w in text.split())


def _camel_tag(phrase: str) -> str:
    return "#" + "".join(w[:1].upper() + w[1:] for w in re.findall(r"[A-Za-z0-9]+", phrase))


class MockGenerator(ContentGenerator):
    name = "mock"

    def _subject(self, brief: dict[str, Any]) -> tuple[str, list[str]]:
        uc = brief.get("user_context") or {}
        kws: list[str] = list(brief.get("video_keywords") or [])
        topic = uc.get("topic")
        if topic:
            subject = topic
        elif kws:
            subject = " ".join(kws[:3])
        else:
            subject = "this video"
        keywords = list(dict.fromkeys([*tokenize(topic or ""), *kws]))[:10]
        return subject, keywords

    def _hashtags(self, subject: str, keywords: list[str], n: int) -> list[str]:
        words = tokenize(subject)
        tags = [_camel_tag(" ".join(words[-2:]))] if len(words) >= 2 else []
        tags += [_camel_tag(k) for k in keywords]
        return list(dict.fromkeys(t for t in tags if len(t) > 2))[:n] or ["#Video"]

    def _cta(self, brief: dict[str, Any], verb: str) -> str:
        tone = ((brief.get("user_context") or {}).get("tone") or "").lower()
        if "professional" in tone or "formal" in tone:
            return f"{verb} if you found this useful, and share your perspective in the comments."
        return f"{verb} if this helped — and tell us in the comments what you'd like to see next!"

    def generate(self, brief: dict[str, Any], target_key: str, instructions: str | None = None) -> dict[str, Any]:
        ensure_evidence(brief)
        subject, keywords = self._subject(brief)
        uc = brief.get("user_context") or {}
        audience = uc.get("audience")
        context = uc.get("context")
        nice = _title_case(subject)
        for_who = f" for {audience}" if audience else ""
        summary = context or f"A short video about {subject}{for_who}."
        transcript = brief.get("transcript") or ""
        first_line = re.split(r"(?<=[.!?])\s", transcript.strip())[0] if transcript else ""
        tags = self._hashtags(subject, keywords, 6)
        notes = [MOCK_NOTE]
        if brief.get("evidence_level") != "video":
            notes.append("No speech or visuals were analysed; copy is based on your topic/context only.")
        lang = (brief.get("output_language") or "English").lower()
        if lang not in ("english", "en", "auto"):
            notes.append(f"Mock mode writes English only; requested language was {brief['output_language']}.")
        if instructions:
            notes.append(f"Extra instructions are ignored in mock mode: {instructions[:80]}")

        if target_key == "youtube:shorts":
            data = {
                "title": f"{nice} in Under a Minute",
                "hook": f"Here's what you need to know about {subject}.",
                "description": f"{summary}\n\n{' '.join(tags[:3])}",
                "primary_keywords": keywords[:3] or [subject],
                "secondary_keywords": keywords[3:8],
                "tags": [subject, *keywords][:12],
                "hashtags": [*tags[:3], "#Shorts"],
                "call_to_action": self._cta(brief, "Subscribe"),
                "thumbnail_text": _title_case(" ".join(subject.split()[:4])),
            }
        elif target_key == "youtube:long_form":
            bullets = "\n".join(f"• {_title_case(k)}" for k in keywords[:4]) or f"• {nice}"
            data = {
                "title": f"{nice}: A Complete Walkthrough{for_who.title()}",
                "description": (
                    f"{summary}\n\nIn this video:\n{bullets}\n\n"
                    + (f'"{first_line}"\n\n' if first_line else "")
                    + "Questions? Leave a comment below.\n\n"
                    + " ".join(tags[:4])
                ),
                "primary_keywords": keywords[:3] or [subject],
                "secondary_keywords": keywords[3:10],
                "tags": [subject, f"{subject} guide", *keywords][:15],
                "hashtags": tags[:4],
                "call_to_action": self._cta(brief, "Subscribe and like"),
                "pinned_comment": f"What's your biggest question about {subject}? Drop it below 👇",
                "thumbnail_text": _title_case(" ".join(subject.split()[:3])),
            }
        elif target_key == "instagram:reels":
            data = {
                "hook": f"Stop scrolling if you care about {subject} 👀",
                "caption": (
                    f"{summary}\n\nSave this for later and send it to someone who needs it."
                    + (f"\n\nMade for {audience}." if audience else "")
                ),
                "hashtags": tags[:6],
                "call_to_action": "Save this Reel and share it with a friend 💬",
                "cover_text": _title_case(" ".join(subject.split()[:4])),
            }
        elif target_key == "tiktok:video":
            data = {
                "hook": f"Nobody talks about this part of {subject}…",
                "caption": f"{_title_case(subject)} explained{for_who} {' '.join(tags[:2])}".strip(),
                "hashtags": [*tags[:4], "#LearnOnTikTok"],
                "keywords": [subject, *keywords[:4], *(f"{k} for beginners" for k in keywords[:1])][:8],
                "call_to_action": "Follow for part 2 and comment your questions!",
            }
        elif target_key == "facebook:reels":
            data = {
                "title": f"Have you ever wondered about {subject}?",
                "caption": (
                    f"{summary}\n\nWe'd love to hear your experience — share it in the comments "
                    "and pass this along to anyone who might find it helpful."
                ),
                "hashtags": tags[:4],
                "call_to_action": "Share this with a friend and tell us what you think 👇",
            }
        else:  # pragma: no cover - guarded by TARGETS
            raise GenerationError("unknown_target", f"Unknown target {target_key}")
        data["notes"] = notes
        try:
            return validate_content(target_key, data)
        except ContentValidationError:
            return force_fit(target_key, data)

    def regenerate_field(self, brief, target_key, current, field, instructions=None):
        ensure_evidence(brief)
        subject, keywords = self._subject(brief)
        alternatives: dict[str, Any] = {
            "title": f"The Truth About {_title_case(subject)}",
            "hook": f"Wait until you see this about {subject}.",
            "description": f"Everything about {subject}, explained simply. (mock alternative)",
            "caption": f"Here's a different take on {subject}. What do you think? (mock alternative)",
            "call_to_action": "Comment your thoughts and follow for more.",
            "thumbnail_text": _title_case(" ".join(subject.split()[:2])) + "?",
            "cover_text": "Watch This",
            "pinned_comment": f"Which part of {subject} should I cover next?",
            "hashtags": [_camel_tag(k) for k in reversed(keywords[:5])] or ["#Video"],
            "tags": list(reversed([subject, *keywords]))[:12],
            "keywords": [f"how to {subject}", f"{subject} explained"],
            "primary_keywords": [f"{subject} explained"],
            "secondary_keywords": [f"{k} ideas" for k in keywords[:5]],
        }
        if field not in alternatives:
            raise GenerationError("field_not_regenerable", f"The field '{field}' cannot be regenerated.")
        return alternatives[field]


def get_generator() -> ContentGenerator:
    if get_settings().ai_provider == "openai":
        return OpenAIGenerator()
    return MockGenerator()
