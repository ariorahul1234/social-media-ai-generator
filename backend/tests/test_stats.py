from __future__ import annotations

from tests.conftest import make_user, requires_ffmpeg, upload


def test_stats_empty(client, auth):
    body = client.get("/api/v1/stats", headers=auth).json()
    assert body["total_videos"] == 0
    assert body["success_rate"] is None
    assert len(body["days"]) == 14 and body["drafts_per_day"] == [0] * 14
    assert body["activity"] == []


@requires_ffmpeg
def test_stats_counts_only_own_data(client, auth, sample_video, silent_video):
    ok = upload(client, auth, sample_video, topic="Pasta", platforms="tiktok,instagram")
    client.post(f"/api/v1/videos/{ok['id']}/analyze", headers=auth)
    bad = upload(client, auth, silent_video, platforms="tiktok")  # no topic → insufficient evidence
    client.post(f"/api/v1/videos/{bad['id']}/analyze", headers=auth)

    body = client.get("/api/v1/stats?days=7", headers=auth).json()
    assert body["total_videos"] == 2
    assert body["completed_videos"] == 1 and body["failed_videos"] == 1
    assert body["success_rate"] == 50
    assert body["total_drafts"] == 2
    assert body["drafts_per_day"][-1] == 2 and body["videos_per_day"][-1] == 2
    assert len(body["days"]) == 7
    states = {(a["video_title"], a["state"]) for a in body["activity"]}
    assert ("Pasta", "completed") in states and ("silent.mp4", "failed") in states

    other = make_user(client)
    assert client.get("/api/v1/stats", headers=other).json()["total_videos"] == 0
