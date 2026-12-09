from __future__ import annotations

import pytest

from app.core.config import Settings, get_settings


@pytest.fixture
def demo_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "demo_login", True)


def test_demo_login_accepts_anything(client, demo_on):
    r1 = client.post("/api/v1/auth/login", json={"email": "Aritra", "password": "x"})
    assert r1.status_code == 200, r1.text
    assert r1.json()["user"]["email"] == "aritra@demo.local"

    # Same name, different password → same account, still signs in.
    r2 = client.post("/api/v1/auth/login", json={"email": "aritra", "password": "anything-else"})
    assert r2.status_code == 200
    assert r2.json()["user"]["id"] == r1.json()["user"]["id"]

    r3 = client.post("/api/v1/auth/login", json={"email": "me@example.com", "password": "1"})
    assert r3.json()["user"]["email"] == "me@example.com"
    token = r3.json()["access_token"]
    assert client.get("/api/v1/history", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert client.get("/api/v1/health").json()["demo_login"] is True


def test_demo_login_off_requires_real_credentials(client):
    assert get_settings().demo_login_enabled is False  # APP_ENV=test
    resp = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "x"})
    assert resp.status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": "x"}).status_code == 401
    assert client.get("/api/v1/health").json()["demo_login"] is False


def test_demo_login_defaults():
    assert Settings(app_env="development").demo_login_enabled is True
    assert Settings(app_env="development", demo_login=False).demo_login_enabled is False
    with pytest.raises(ValueError):
        Settings(app_env="production", demo_login=True, jwt_secret="x" * 40)
    assert Settings(app_env="production", jwt_secret="x" * 40).demo_login_enabled is False
