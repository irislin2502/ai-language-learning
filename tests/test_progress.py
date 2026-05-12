"""Tests for /api/v1/progress endpoints."""
import pytest


def test_dashboard_requires_auth(client):
    resp = client.get("/api/v1/progress/dashboard")
    assert resp.status_code == 401


def test_dashboard_english(client, auth_headers):
    resp = client.get("/api/v1/progress/dashboard?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert "total_words_learned" in d
    assert "streak_days" in d
    assert "xp" in d
    assert "due_count" in d
    assert "recent_activity" in d
    assert len(d["recent_activity"]) == 7


def test_dashboard_japanese(client, auth_headers):
    resp = client.get("/api/v1/progress/dashboard?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0


def test_history(client, auth_headers):
    resp = client.get("/api/v1/progress/history?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)


def test_calendar_view(client, auth_headers):
    resp = client.get("/api/v1/progress/calendar?year=2026&month=4&language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert data["data"]["month"] == 4
    assert data["data"]["year"] == 2026
    assert len(data["data"]["calendar"]) == 30


def test_save_session(client, auth_headers):
    resp = client.post(
        "/api/v1/progress/session",
        params={"language": "en", "session_type": "vocab", "words_studied": 5, "score": 100, "duration_seconds": 60},
        headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "session_id" in data["data"]


def test_streak_requires_auth(client):
    resp = client.get("/api/v1/progress/streak")
    assert resp.status_code == 401


def test_streak_endpoint(client, auth_headers):
    resp = client.get("/api/v1/progress/streak", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert "current_streak" in d
    assert "longest_streak" in d
    assert isinstance(d["current_streak"], int)
    assert isinstance(d["longest_streak"], int)


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"]["status"] == "ok"


def test_stats_requires_auth(client):
    resp = client.get("/api/v1/progress/stats")
    assert resp.status_code == 401


def test_stats_english(client, auth_headers):
    resp = client.get("/api/v1/progress/stats?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert "mastery_breakdown" in d
    assert "total_tracked" in d
    assert "level_distribution" in d
    assert "last_30_days" in d
    mb = d["mastery_breakdown"]
    assert "new" in mb
    assert "learning" in mb
    assert "review" in mb
    assert "mastered" in mb


def test_stats_japanese(client, auth_headers):
    resp = client.get("/api/v1/progress/stats?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "mastery_breakdown" in data["data"]


def test_today_progress_empty(client, auth_headers):
    """Today progress returns 0 when no sessions yet today."""
    resp = client.get("/api/v1/progress/today?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert "today_words" in d
    assert "today_xp" in d
    assert "sessions_today" in d
    assert d["today_words"] >= 0
    assert d["today_xp"] >= 0


def test_today_progress_japanese(client, auth_headers):
    """Today progress works for Japanese too."""
    resp = client.get("/api/v1/progress/today?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert data["data"]["language"] == "ja"
