"""Speech transcription service abstraction.

Statuses:
* ``completed``   – speech was transcribed (``text`` is the real transcript)
* ``no_audio``    – the video has no audio track
* ``no_speech``   – audio exists but no speech was recognised
* ``unavailable`` – no transcription provider is configured (mock mode)
* ``failed``      – the provider call failed (``error`` explains why)

The mock implementation never returns invented text.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from app.core.config import get_settings
from app.services.ai_client import AIProviderError, describe_provider_error


@dataclass
class TranscriptResult:
    status: str
    text: str | None = None
    language: str | None = None
    error: str | None = None
    segments: list[dict] = field(default_factory=list)


class Transcriber(ABC):
    name = "base"

    @abstractmethod
    def transcribe(self, audio_path: Path | None) -> TranscriptResult: ...


class MockTranscriber(Transcriber):
    name = "mock"

    def transcribe(self, audio_path: Path | None) -> TranscriptResult:
        if audio_path is None:
            return TranscriptResult(status="no_audio", error="The video has no audio track.")
        return TranscriptResult(
            status="unavailable",
            error="Speech transcription was not performed: AI_PROVIDER=mock (no OpenAI API key configured).",
        )


class OpenAITranscriber(Transcriber):  # pragma: no cover - requires network credentials
    name = "openai"

    def transcribe(self, audio_path: Path | None) -> TranscriptResult:
        if audio_path is None:
            return TranscriptResult(status="no_audio", error="The video has no audio track.")
        s = get_settings()
        size_mb = audio_path.stat().st_size / (1024 * 1024)
        if size_mb > s.max_audio_upload_mb:
            return TranscriptResult(
                status="failed",
                error=f"Extracted audio is {size_mb:.1f} MB, above the provider limit. Upload a shorter video.",
            )
        from app.services.ai_client import get_openai_client

        model = s.openai_transcribe_model
        verbose = model.startswith("whisper")
        try:
            with audio_path.open("rb") as fh:
                resp = get_openai_client().audio.transcriptions.create(
                    model=model,
                    file=fh,
                    response_format="verbose_json" if verbose else "json",
                )
        except Exception as exc:
            err: AIProviderError = describe_provider_error(exc)
            return TranscriptResult(status="failed", error=f"Transcription failed: {err.message}")

        text = (getattr(resp, "text", "") or "").strip()
        language = getattr(resp, "language", None)
        segments = []
        for seg in getattr(resp, "segments", None) or []:
            start = getattr(seg, "start", None) if not isinstance(seg, dict) else seg.get("start")
            end = getattr(seg, "end", None) if not isinstance(seg, dict) else seg.get("end")
            seg_text = getattr(seg, "text", None) if not isinstance(seg, dict) else seg.get("text")
            segments.append({"start": start, "end": end, "text": (seg_text or "").strip()})
        if len(text) < 3:
            return TranscriptResult(status="no_speech", language=language, error="No speech was detected.")
        return TranscriptResult(status="completed", text=text, language=language, segments=segments)


def get_transcriber() -> Transcriber:
    if get_settings().ai_provider == "openai":
        return OpenAITranscriber()
    return MockTranscriber()
