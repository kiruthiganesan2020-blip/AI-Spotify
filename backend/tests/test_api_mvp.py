from fastapi.testclient import TestClient

from app.api.v1.endpoints import chat as chat_endpoint
from app.core.config import settings
from app.main import app, rate_limit_store


client = TestClient(app)


def _demo_headers():
    response = client.post("/api/v1/auth/dev")
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoints_are_available():
    root_response = client.get("/health")
    versioned_response = client.get("/api/v1/health/")

    assert root_response.status_code == 200
    assert root_response.json()["status"] == "healthy"
    assert root_response.headers["X-Content-Type-Options"] == "nosniff"
    assert root_response.headers["X-Frame-Options"] == "DENY"
    assert root_response.headers["X-Request-ID"]
    assert versioned_response.status_code == 200
    assert versioned_response.json()["status"] == "healthy"


def test_metrics_endpoint_is_scrapeable():
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "ai_spotify_requests_total" in response.text


def test_demo_auth_returns_user_and_token():
    response = client.post("/api/v1/auth/dev")

    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]
    assert payload["user"]["display_name"] == "Demo Listener"


def test_demo_chat_returns_recommendations_with_synced_lyrics_and_audio():
    chat_endpoint._generate_demo_mix_audio_url.cache_clear()

    response = client.post(
        "/api/v1/chat/",
        headers=_demo_headers(),
        json={
            "message": "Create relaxing music with lyrics audio",
            "session_id": None,
            "spotify_access_token": None,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["context"]["mode"] == "development-demo"
    assert payload["recommendations"]

    first_track = payload["recommendations"][0]
    assert first_track["lyrics"]
    assert first_track["lyrics_synced"]
    assert first_track["lyrics_audio"]["type"] == "mixed_wav"
    assert first_track["lyrics_audio_url"].startswith("data:audio/wav;base64,UklG")


def test_demo_playlist_creation_is_persisted_in_memory():
    response = client.post(
        "/api/v1/playlists/",
        headers=_demo_headers(),
        json={
            "name": "Demo Playlist",
            "description": "Created during test",
            "track_uris": ["spotify:track:demo-relax-1"],
            "tracks": [{"name": "Bloom", "artists": ["The Paper Kites"]}],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["demo"] is True
    assert payload["track_count"] == 1
    assert payload["playlist_id"].startswith("demo-")


def test_spotify_refresh_requires_oauth_configuration(monkeypatch):
    monkeypatch.setattr(settings, "SPOTIFY_CLIENT_ID", "")
    monkeypatch.setattr(settings, "SPOTIFY_CLIENT_SECRET", "")

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "refresh-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Spotify OAuth is not configured"


def test_demo_auth_is_disabled_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    response = client.post("/api/v1/auth/dev")

    assert response.status_code == 404


def test_rate_limit_returns_429(monkeypatch):
    rate_limit_store.clear()
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 1)

    first_response = client.get("/health")
    second_response = client.get("/health")

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json()["detail"] == "Rate limit exceeded"
