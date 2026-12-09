from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from tests.conftest import make_user, requires_ffmpeg, upload


def _completed_video(client, auth, path, **form):
    video = upload(client, auth, path, topic=form.pop("topic", "Home workout routine"), **form)
    resp = client.post(f"/api/v1/videos/{video['id']}/analyze", headers=auth)
    assert resp.status_code == 202
    return video


@requires_ffmpeg
def test_edit_validate_and_revert(client, auth, sample_video):
    video = _completed_video(client, auth, sample_video, platforms="instagram")
    result = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()[0]

    resp = client.patch(f"/api/v1/results/{result['id']}", headers=auth,
                        json={"fields": {"caption": "My edited caption", "hashtags": "fitness, #Home Workout"}})
    assert resp.status_code == 200, resp.text
    edited = resp.json()
    assert edited["is_edited"] is True
    assert edited["content"]["caption"] == "My edited caption"
    assert edited["content"]["hashtags"] == ["#fitness", "#HomeWorkout"]
    assert edited["original"]["caption"] != "My edited caption"
    assert edited["version"] == result["version"] + 1

    too_long = client.patch(f"/api/v1/results/{result['id']}", headers=auth, json={"fields": {"hook": "x" * 151}})
    assert too_long.status_code == 422
    unknown = client.patch(f"/api/v1/results/{result['id']}", headers=auth, json={"fields": {"title": "nope"}})
    assert unknown.status_code == 422

    reverted = client.post(f"/api/v1/results/{result['id']}/revert", headers=auth).json()
    assert reverted["is_edited"] is False
    assert reverted["content"] == reverted["original"]


@requires_ffmpeg
def test_regenerate_field_keeps_other_edits(client, auth, sample_video):
    video = _completed_video(client, auth, sample_video, platforms="tiktok")
    result = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()[0]
    client.patch(f"/api/v1/results/{result['id']}", headers=auth, json={"fields": {"caption": "Keep me"}})

    resp = client.post(f"/api/v1/results/{result['id']}/regenerate", headers=auth, json={"field": "hook"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["content"]["caption"] == "Keep me"
    assert body["content"]["hook"] != result["content"]["hook"]

    whole = client.post(f"/api/v1/results/{result['id']}/regenerate", headers=auth, json={}).json()
    assert whole["is_edited"] is False

    bad = client.post(f"/api/v1/results/{result['id']}/regenerate", headers=auth, json={"field": "notes"})
    assert bad.status_code == 422


@requires_ffmpeg
def test_other_users_cannot_access_resources(client, auth, sample_video):
    video = _completed_video(client, auth, sample_video, platforms="facebook")
    result = client.get(f"/api/v1/videos/{video['id']}/results", headers=auth).json()[0]
    job_id = client.get(f"/api/v1/videos/{video['id']}", headers=auth).json()["latest_job"]["id"]

    intruder = make_user(client)
    vid = video["id"]
    checks = [
        client.get(f"/api/v1/videos/{vid}", headers=intruder),
        client.get(f"/api/v1/videos/{vid}/results", headers=intruder),
        client.get(f"/api/v1/videos/{vid}/thumbnail", headers=intruder),
        client.get(f"/api/v1/videos/{vid}/frames/0", headers=intruder),
        client.get(f"/api/v1/videos/{vid}/export", headers=intruder),
        client.post(f"/api/v1/videos/{vid}/analyze", headers=intruder),
        client.get(f"/api/v1/jobs/{job_id}", headers=intruder),
        client.patch(f"/api/v1/results/{result['id']}", headers=intruder, json={"fields": {"caption": "hack"}}),
        client.post(f"/api/v1/results/{result['id']}/regenerate", headers=intruder, json={}),
        client.delete(f"/api/v1/videos/{vid}", headers=intruder),
    ]
    assert [c.status_code for c in checks] == [404] * len(checks)
    assert client.get("/api/v1/history", headers=intruder).json()["total"] == 0
    # The owner's data is intact.
    assert client.get(f"/api/v1/videos/{vid}", headers=auth).status_code == 200


@requires_ffmpeg
def test_history_export_and_delete(client, auth, sample_video):
    video = _completed_video(client, auth, sample_video, platforms="youtube,instagram",
                             youtube_formats="long_form", topic="Budget travel in Lisbon")
    hist = client.get("/api/v1/history", headers=auth).json()
    assert hist["total"] == 1
    item = hist["items"][0]
    assert item["result_count"] == 2 and item["status"] == "completed"
    assert client.get("/api/v1/history?q=lisbon", headers=auth).json()["total"] == 1
    assert client.get("/api/v1/history?q=paris", headers=auth).json()["total"] == 0

    md = client.get(f"/api/v1/videos/{video['id']}/export?format=markdown", headers=auth)
    assert md.status_code == 200 and "## YouTube (long-form)" in md.text and "## Instagram Reels" in md.text
    js = client.get(f"/api/v1/videos/{video['id']}/export?format=json", headers=auth).json()
    assert len(js["results"]) == 2

    storage_dir = Path(get_settings().storage_dir)
    assert any(storage_dir.rglob("source.mp4"))
    resp = client.delete(f"/api/v1/videos/{video['id']}", headers=auth)
    assert resp.status_code == 204
    assert client.get(f"/api/v1/videos/{video['id']}", headers=auth).status_code == 404
    assert client.get("/api/v1/history", headers=auth).json()["total"] == 0
    assert not any(storage_dir.rglob("*.mp4"))
    assert not any(storage_dir.rglob("*.jpg"))


@requires_ffmpeg
def test_daily_quota(client, auth, sample_video, monkeypatch):
    monkeypatch.setattr(get_settings(), "daily_job_quota", 1)
    video = _completed_video(client, auth, sample_video, platforms="tiktok")
    resp = client.post(f"/api/v1/videos/{video['id']}/analyze", headers=auth)
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "quota_exceeded"
