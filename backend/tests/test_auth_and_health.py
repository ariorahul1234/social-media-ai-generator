from __future__ import annotations


def test_health(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["database"] == "ok"
    assert body["ai_provider"] == "mock"
    assert "openai_api_key" not in str(body).lower()


def test_register_login_me(client):
    resp = client.post("/api/v1/auth/register", json={"email": "A@Example.com", "password": "password123"})
    assert resp.status_code == 201
    assert resp.json()["user"]["email"] == "a@example.com"

    dup = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "password123"})
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "email_taken"

    bad = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert bad.status_code == 401

    ok = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "password123"})
    token = ok.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "a@example.com"


def test_short_password_rejected(client):
    resp = client.post("/api/v1/auth/register", json={"email": "b@example.com", "password": "short"})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_requires_auth(client):
    for method, path in [("get", "/api/v1/history"), ("get", "/api/v1/videos/x"), ("get", "/api/v1/jobs/x"),
                         ("patch", "/api/v1/results/x"), ("delete", "/api/v1/videos/x")]:
        resp = getattr(client, method)(path)
        assert resp.status_code == 401, path


def test_invalid_token(client):
    resp = client.get("/api/v1/history", headers={"Authorization": "Bearer not-a-token"})
    assert resp.status_code == 401


def test_platform_catalog(client):
    targets = client.get("/api/v1/platforms").json()
    keys = {t["key"] for t in targets}
    assert keys == {"youtube:shorts", "youtube:long_form", "instagram:reels", "tiktok:video", "facebook:reels"}
    yt = next(t for t in targets if t["key"] == "youtube:long_form")
    names = [f["name"] for f in yt["fields"]]
    assert "title" in names and "tags" in names and "pinned_comment" in names
    ig = next(t for t in targets if t["key"] == "instagram:reels")
    assert "title" not in [f["name"] for f in ig["fields"]]  # irrelevant fields are not forced


def test_settings_roundtrip(client, auth):
    resp = client.put(
        "/api/v1/settings", headers=auth,
        json={"default_language": "Spanish", "default_tone": "professional", "default_audience": "chefs",
              "default_platforms": ["tiktok"], "default_youtube_formats": ["long_form"]},
    )
    assert resp.status_code == 200
    assert client.get("/api/v1/settings", headers=auth).json()["default_platforms"] == ["tiktok"]
    bad = client.put("/api/v1/settings", headers=auth, json={"default_platforms": ["myspace"]})
    assert bad.status_code == 422
