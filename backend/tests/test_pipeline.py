"""End-to-end processing with the inline job runner and mock/fake providers."""

from __future__ import annotations

from pathlib import Path

from app.schemas.content import validate_content
from app.services import pipeline
from app.services.transcription import Transcriber, TranscriptResult
from tests.conftest import requires_ffmpeg, upload

ALL_TARGETS = {"youtube:shorts", "youtube:long_form", "instagram:reels", "tiktok:video", "facebook:reels"}


def _analyze(client, auth, video_id, **body):
    resp = client.post(f"/api/v1/videos/{video_id}/analyze", headers=auth, json=body or None)
    assert resp.status_code == 202, resp.text
    job = client.get(f"/api/v1/jobs/{resp.json()['id']}", headers=auth).json()
    return job


@requires_ffmpeg
def test_full_pipeline_mock_mode(client, auth, sample_video):
    video = upload(client, auth, sample_video, topic="Sourdough bread basics", audience="home bakers")
    job = _analyze(client, auth, video["id"])
    assert job["state"] == "completed", job
    assert job["progress"] == 100

    detail = client.get(f"/api/v1/videos/{video['id']}", headers=auth).json()
    assert detail["status"] == "completed"
    analysis = detail["analysis"]
    # Mock mode must report unavailable analysis honestly — no invented transcript/observations.
    assert analysis["transcript_status"] == "unavailable"
    assert analysis["transcript"] is None
    assert analysis["visual_status"] == "unavailable"
    assert analysis["visual_observations"] == []
    assert any("mock" in w.lower() for w in analysis["warnings"])
    assert analysis["content_brief"]["evidence_level"] == "user_context_only"
    assert len(analysis["frames"]) == 3
    assert detail["has_thumbnail"] is True

    results = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()
    assert {r["target"] for r in results} == ALL_TARGETS
    for r in results:
        validate_content(r["target"], r["content"])  # schema-valid
        assert any("MOCK MODE" in n for n in r["content"]["notes"])
    # Outputs are tailored, not duplicated across platforms.
    first_lines = [r["content"].get("hook") or r["content"].get("title") for r in results]
    assert len(set(first_lines)) == len(first_lines)

    # Frames and thumbnail are served only to the owner.
    assert client.get(f"/api/v1/videos/{video['id']}/thumbnail", headers=auth).status_code == 200
    assert client.get(f"/api/v1/videos/{video['id']}/frames/0", headers=auth).headers["content-type"] == "image/jpeg"


@requires_ffmpeg
def test_no_evidence_fails_recoverably_then_retry_with_topic(client, auth, silent_video):
    video = upload(client, auth, silent_video)  # no topic, no audio, mock vision → nothing to write about
    job = _analyze(client, auth, video["id"])
    assert job["state"] == "failed"
    assert job["error_code"] == "insufficient_evidence"
    assert job["recoverable"] is True
    detail = client.get(f"/api/v1/videos/{video['id']}", headers=auth).json()
    assert detail["status"] == "failed"
    assert detail["analysis"]["transcript_status"] == "no_audio"

    retry = _analyze(
        client, auth, video["id"],
        options={"topic": "Desk setup tour", "platforms": ["tiktok"], "youtube_formats": []},
    )
    assert retry["state"] == "completed", retry
    results = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()
    assert [r["target"] for r in results] == ["tiktok:video"]


class FakeTranscriber(Transcriber):
    name = "fake"

    def transcribe(self, audio_path: Path | None) -> TranscriptResult:
        text = ("Today we bake sourdough bread. Sourdough needs a healthy starter, flour, water and salt. "
                "We shape the sourdough loaf and bake it in a hot dutch oven until the crust is golden. ") * 2
        return TranscriptResult(status="completed", text=text, language="english")


@requires_ffmpeg
def test_transcript_drives_brief_and_topic_conflict_warning(client, auth, sample_video, monkeypatch):
    monkeypatch.setattr(pipeline, "get_transcriber", lambda: FakeTranscriber())
    video = upload(client, auth, sample_video, topic="Cryptocurrency trading", platforms="instagram")
    job = _analyze(client, auth, video["id"])
    assert job["state"] == "completed"
    analysis = client.get(f"/api/v1/videos/{video['id']}", headers=auth).json()["analysis"]
    assert analysis["transcript_status"] == "completed"
    assert "sourdough" in analysis["transcript"].lower()
    brief = analysis["content_brief"]
    assert brief["evidence_level"] == "video"
    assert "sourdough" in brief["video_keywords"]
    assert any("was not found in the transcript" in w for w in analysis["warnings"])


@requires_ffmpeg
def test_generate_additional_platform_keeps_existing(client, auth, sample_video):
    video = upload(client, auth, sample_video, topic="Morning stretches", platforms="instagram")
    _analyze(client, auth, video["id"])
    before = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()
    assert [r["target"] for r in before] == ["instagram:reels"]

    resp = client.post(f"/api/v1/videos/{video['id']}/generate", headers=auth,
                       json={"platforms": ["youtube"], "youtube_formats": ["long_form"]})
    assert resp.status_code == 202
    after = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()
    assert [r["target"] for r in after] == ["youtube:long_form", "instagram:reels"]
    ig_after = next(r for r in after if r["target"] == "instagram:reels")
    assert ig_after["version"] == before[0]["version"]  # untouched


@requires_ffmpeg
def test_analyze_conflict_while_job_active(client, auth, sample_video):
    from app import db as db_module
    from app.models import GenerationJob

    video = upload(client, auth, sample_video, topic="x")
    with db_module.SessionLocal() as s:
        s.add(GenerationJob(video_id=video["id"], owner_id=_owner(s, video["id"]),
                            job_type="analyze", state="processing", payload={}))
        s.commit()
    resp = client.post(f"/api/v1/videos/{video['id']}/analyze", headers=auth)
    assert resp.status_code == 409


def _owner(session, video_id):
    from app.models import Video

    return session.get(Video, video_id).owner_id
