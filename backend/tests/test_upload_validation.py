from __future__ import annotations

import io

from tests.conftest import requires_ffmpeg, upload


def _post(client, auth, name, data, ctype="video/mp4"):
    return client.post("/api/v1/videos", headers=auth, files={"file": (name, io.BytesIO(data), ctype)})


def test_rejects_unsupported_extension(client, auth):
    resp = _post(client, auth, "notes.txt", b"hello", "text/plain")
    assert resp.status_code == 415
    assert resp.json()["error"]["code"] == "unsupported_file_type"


def test_rejects_non_video_mime(client, auth):
    resp = _post(client, auth, "clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"0" * 100, "image/png")
    assert resp.status_code == 415


def test_rejects_wrong_magic_bytes(client, auth):
    resp = _post(client, auth, "clip.mp4", b"this is definitely not an mp4 file" * 10)
    assert resp.status_code == 415
    assert resp.json()["error"]["code"] == "invalid_media"


def test_rejects_oversized_file(client, auth):
    data = b"\x00\x00\x00\x18ftypmp42" + b"0" * (6 * 1024 * 1024)  # MAX_UPLOAD_MB=5 in tests
    resp = _post(client, auth, "big.mp4", data)
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "file_too_large"


@requires_ffmpeg
def test_rejects_fake_container(client, auth):
    resp = _post(client, auth, "fake.mp4", b"\x00\x00\x00\x18ftypmp42" + b"garbage" * 500)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "invalid_media"


@requires_ffmpeg
def test_rejects_invalid_platform(client, auth, sample_video):
    with sample_video.open("rb") as fh:
        resp = client.post("/api/v1/videos", headers=auth, files={"file": ("a.mp4", fh, "video/mp4")},
                           data={"platforms": "myspace"})
    assert resp.status_code == 422


@requires_ffmpeg
def test_accepts_valid_video(client, auth, sample_video):
    video = upload(client, auth, sample_video, topic="Testing uploads")
    assert video["status"] == "uploaded"
    assert video["has_audio"] is True
    assert 2.5 < video["duration_seconds"] < 3.5
    assert video["width"] == 320 and video["height"] == 240
    assert video["options"]["topic"] == "Testing uploads"
    assert video["options"]["youtube_formats"] == ["shorts", "long_form"]
