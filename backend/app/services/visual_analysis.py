"""Visual frame analysis service abstraction.

Only a bounded number of sampled, downscaled frames is sent to the multimodal
model (``FRAME_SAMPLE_COUNT``, ``FRAME_MAX_WIDTH``, ``detail=low``).

Statuses: ``completed`` | ``no_frames`` | ``unavailable`` (mock mode) | ``failed``.
The mock implementation never invents observations.
"""

from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.services.ai_client import AIProviderError, chat_json


@dataclass
class VisualResult:
    status: str
    summary: str | None = None
    observations: list[dict] = field(default_factory=list)
    on_screen_text: list[str] = field(default_factory=list)
    error: str | None = None


class _FrameObservation(BaseModel):
    frame: int
    description: str = Field(max_length=600)


class _VisualOut(BaseModel):
    summary: str = Field(max_length=2000)
    frames: list[_FrameObservation] = Field(default_factory=list)
    on_screen_text: list[str] = Field(default_factory=list)
    setting: str | None = None
    people: str | None = None


VISION_SYSTEM_PROMPT = """You describe sampled frames from a user's video so that social-media copy can be written later.
Rules:
- Describe ONLY what is clearly visible. Do not guess names, brands, locations or events that are not visible.
- If something is uncertain, say so ("appears to be").
- Transcribe legible on-screen text exactly; skip illegible text.
- Do not identify real people by name unless their name is shown on screen.
Return JSON: {"summary": str, "frames": [{"frame": int, "description": str}],
"on_screen_text": [str], "setting": str|null, "people": str|null}"""


class VisualAnalyzer(ABC):
    name = "base"

    @abstractmethod
    def analyze(self, frames: list[tuple[Path, float]]) -> VisualResult: ...


class MockVisualAnalyzer(VisualAnalyzer):
    name = "mock"

    def analyze(self, frames: list[tuple[Path, float]]) -> VisualResult:
        if not frames:
            return VisualResult(status="no_frames", error="No frames could be extracted from the video.")
        return VisualResult(
            status="unavailable",
            error=(
                f"{len(frames)} frames were sampled, but visual AI analysis was not performed: "
                "AI_PROVIDER=mock (no OpenAI API key configured)."
            ),
        )


class OpenAIVisualAnalyzer(VisualAnalyzer):  # pragma: no cover - requires network credentials
    name = "openai"

    def analyze(self, frames: list[tuple[Path, float]]) -> VisualResult:
        if not frames:
            return VisualResult(status="no_frames", error="No frames could be extracted from the video.")
        content: list[dict] = [
            {
                "type": "text",
                "text": "Frames in chronological order with timestamps (seconds): "
                + ", ".join(f"frame {i} @ {ts:.1f}s" for i, (_, ts) in enumerate(frames)),
            }
        ]
        for path, _ in frames:
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            content.append(
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}}
            )
        try:
            raw = chat_json(get_settings().openai_vision_model, VISION_SYSTEM_PROMPT, content, temperature=0.2)
            parsed = _VisualOut.model_validate(raw)
        except AIProviderError as exc:
            return VisualResult(status="failed", error=f"Visual analysis failed: {exc.message}")
        except ValidationError:
            return VisualResult(status="failed", error="Visual analysis returned an unexpected format.")

        observations = []
        for obs in parsed.frames:
            if 0 <= obs.frame < len(frames):
                observations.append(
                    {"frame": obs.frame, "timestamp": frames[obs.frame][1], "description": obs.description}
                )
        summary = parsed.summary
        extras = [x for x in (parsed.setting, parsed.people) if x]
        if extras:
            summary = summary + " " + " ".join(extras)
        return VisualResult(
            status="completed",
            summary=summary.strip(),
            observations=observations,
            on_screen_text=[t.strip() for t in parsed.on_screen_text if t and t.strip()][:30],
        )


def get_visual_analyzer() -> VisualAnalyzer:
    if get_settings().ai_provider == "openai":
        return OpenAIVisualAnalyzer()
    return MockVisualAnalyzer()
