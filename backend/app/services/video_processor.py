"""FFmpeg / ffprobe helpers: media probing, audio extraction and frame sampling."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from app.core.config import get_settings


class MediaError(Exception):
    """Raised when a file is not a usable video or FFmpeg fails."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class MediaInfo:
    duration_seconds: float
    width: int | None
    height: int | None
    has_video: bool
    has_audio: bool
    video_codec: str | None
    audio_codec: str | None
    format_name: str | None

    @property
    def orientation(self) -> str:
        if not self.width or not self.height:
            return "unknown"
        if self.height > self.width * 1.1:
            return "vertical"
        if self.width > self.height * 1.1:
            return "horizontal"
        return "square"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["orientation"] = self.orientation
        return d


def ffmpeg_available() -> bool:
    s = get_settings()
    return bool(shutil.which(s.ffmpeg_path)) and bool(shutil.which(s.ffprobe_path))


def _run(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError as exc:
        raise MediaError(
            "ffmpeg_missing",
            "FFmpeg/ffprobe is not installed on the server. Install FFmpeg and restart.",
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise MediaError("ffmpeg_timeout", "Video processing took too long and was stopped.") from exc


def probe(path: Path) -> MediaInfo:
    s = get_settings()
    proc = _run(
        [s.ffprobe_path, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        timeout=60,
    )
    if proc.returncode != 0:
        raise MediaError("invalid_media", "The file could not be read as a video.")
    try:
        data = json.loads(proc.stdout or b"{}")
    except json.JSONDecodeError as exc:
        raise MediaError("invalid_media", "The file could not be read as a video.") from exc

    streams = data.get("streams", [])
    video = next(
        (
            st
            for st in streams
            if st.get("codec_type") == "video"
            and not (st.get("disposition") or {}).get("attached_pic")
        ),
        None,
    )
    audio = next((st for st in streams if st.get("codec_type") == "audio"), None)

    duration = 0.0
    for candidate in (data.get("format", {}).get("duration"), (video or {}).get("duration")):
        try:
            duration = float(candidate)
            if duration > 0:
                break
        except (TypeError, ValueError):
            continue

    width = height = None
    if video:
        width, height = video.get("width"), video.get("height")
        rotation = _rotation(video)
        if rotation in (90, 270) and width and height:
            width, height = height, width

    return MediaInfo(
        duration_seconds=round(duration, 3),
        width=width,
        height=height,
        has_video=video is not None,
        has_audio=audio is not None,
        video_codec=(video or {}).get("codec_name"),
        audio_codec=(audio or {}).get("codec_name"),
        format_name=data.get("format", {}).get("format_name"),
    )


def _rotation(stream: dict) -> int:
    rot = (stream.get("tags") or {}).get("rotate")
    if rot is None:
        for sd in stream.get("side_data_list") or []:
            if "rotation" in sd:
                rot = sd["rotation"]
                break
    try:
        return abs(int(float(rot))) % 360 if rot is not None else 0
    except (TypeError, ValueError):
        return 0


def validate_media(info: MediaInfo) -> None:
    s = get_settings()
    if not info.has_video:
        raise MediaError("no_video_stream", "The file does not contain a video stream.")
    if info.duration_seconds <= 0:
        raise MediaError("invalid_media", "The video duration could not be determined.")
    if info.duration_seconds < s.min_duration_seconds:
        raise MediaError("too_short", f"The video must be at least {s.min_duration_seconds:g} second(s) long.")
    if info.duration_seconds > s.max_duration_seconds:
        raise MediaError(
            "too_long",
            f"The video is {info.duration_seconds / 60:.1f} minutes long; "
            f"the limit is {s.max_duration_seconds / 60:g} minutes.",
        )


def extract_audio(src: Path, dest: Path) -> Path:
    """Extract a compact mono 16 kHz MP3 suitable for speech transcription."""
    s = get_settings()
    proc = _run(
        [s.ffmpeg_path, "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
         "-b:a", "32k", str(dest)],
        timeout=600,
    )
    if proc.returncode != 0 or not dest.exists() or dest.stat().st_size == 0:
        raise MediaError("audio_extraction_failed", "Audio could not be extracted from the video.")
    return dest


def frame_timestamps(duration: float, count: int) -> list[float]:
    """Evenly spaced timestamps, avoiding the very first/last instant."""
    if duration <= 0 or count <= 0:
        return []
    step = duration / count
    return [round(step * (i + 0.5), 3) for i in range(count)]


def sample_frames(src: Path, duration: float, out_dir: Path) -> list[tuple[Path, float]]:
    """Extract a bounded set of representative JPEG frames. Returns (path, timestamp) pairs."""
    s = get_settings()
    out_dir.mkdir(parents=True, exist_ok=True)
    frames: list[tuple[Path, float]] = []
    for i, ts in enumerate(frame_timestamps(duration, s.frame_sample_count)):
        dest = out_dir / f"frame_{i:02d}.jpg"
        proc = _run(
            [s.ffmpeg_path, "-y", "-v", "error", "-ss", f"{ts}", "-i", str(src), "-frames:v", "1",
             "-vf", f"scale='min({s.frame_max_width},iw)':-2", "-q:v", "4", str(dest)],
            timeout=120,
        )
        if proc.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
            frames.append((dest, ts))
    return frames
