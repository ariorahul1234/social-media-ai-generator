"""Upload validation: extension, declared MIME type, magic bytes, size, then ffprobe."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings
from app.core.errors import AppError

EXT_MIME = {
    ".mp4": "video/mp4",
    ".m4v": "video/x-m4v",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".mkv": "video/x-matroska",
    ".avi": "video/x-msvideo",
}
_CHUNK = 1024 * 1024


def check_extension(filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    allowed = get_settings().allowed_extension_set
    if ext not in allowed or ext not in EXT_MIME:
        raise AppError(
            "unsupported_file_type",
            f"Unsupported file type. Allowed: {', '.join(sorted(allowed))}.",
            415,
        )
    return ext


def check_declared_mime(content_type: str | None) -> None:
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct and not (ct.startswith("video/") or ct == "application/octet-stream"):
        raise AppError("unsupported_file_type", "The uploaded file is not a video.", 415)


def sniff_container(head: bytes, ext: str) -> bool:
    """Check the file's magic bytes match a video container."""
    if ext in (".mp4", ".m4v", ".mov"):
        return len(head) >= 12 and head[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip")
    if ext in (".webm", ".mkv"):
        return head[:4] == b"\x1a\x45\xdf\xa3"
    if ext == ".avi":
        return head[:4] == b"RIFF" and head[8:12] == b"AVI "
    return False


def save_upload_to_temp(stream: BinaryIO, ext: str) -> tuple[Path, int]:
    """Stream to a private temp file, enforcing the size limit. Caller must delete the dir."""
    limit = get_settings().max_upload_bytes
    tmp_dir = Path(tempfile.mkdtemp(prefix="smag-upload-"))
    dest = tmp_dir / f"upload{ext}"
    size = 0
    try:
        with dest.open("wb") as out:
            first = True
            while chunk := stream.read(_CHUNK):
                if first:
                    if not sniff_container(chunk[:16], ext):
                        raise AppError(
                            "invalid_media",
                            "The file content does not look like a valid video for its extension.",
                            415,
                        )
                    first = False
                size += len(chunk)
                if size > limit:
                    raise AppError(
                        "file_too_large",
                        f"The file is larger than the {get_settings().max_upload_mb} MB limit.",
                        413,
                    )
                out.write(chunk)
        if size == 0:
            raise AppError("empty_file", "The uploaded file is empty.", 400)
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
    return dest, size
