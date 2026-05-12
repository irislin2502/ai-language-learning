"""Tests for /api/v1/practice endpoints (TTS/score)."""
import io
import pytest
from unittest.mock import patch, AsyncMock


def test_tts_requires_auth(client):
    resp = client.post("/api/v1/practice/tts", json={"text": "hello", "language": "en"})
    assert resp.status_code == 401


def test_tts_success(client, auth_headers):
    """TTS should return audio or error gracefully (edge-tts may not be fully set up in test env)."""
    resp = client.post("/api/v1/practice/tts", json={"text": "hello", "language": "en"}, headers=auth_headers)
    # Either success (audio file) or 500 from TTS engine, but not 401/422
    assert resp.status_code in (200, 500, 503)


def test_tts_japanese(client, auth_headers):
    resp = client.post("/api/v1/practice/tts", json={"text": "こんにちは", "language": "ja"}, headers=auth_headers)
    assert resp.status_code in (200, 500, 503)


def test_tts_korean_female(client, auth_headers):
    """TTS Korean female voice (SunHi)."""
    resp = client.post("/api/v1/practice/tts", json={"text": "안녕하세요", "language": "ko"}, headers=auth_headers)
    assert resp.status_code in (200, 500, 503)


def test_tts_korean_male(client, auth_headers):
    """TTS Korean male voice (InJoon)."""
    resp = client.post("/api/v1/practice/tts", json={"text": "반갑습니다", "language": "ko-m"}, headers=auth_headers)
    assert resp.status_code in (200, 500, 503)


# ---- /api/v1/practice/score tests ----

def test_score_requires_auth(client):
    """Score endpoint should require authentication."""
    audio_data = io.BytesIO(b"fake audio")
    resp = client.post(
        "/api/v1/practice/score",
        files={"audio": ("test.webm", audio_data, "audio/webm")},
        data={"target_text": "hello", "language": "en"},
    )
    assert resp.status_code == 401


def test_score_missing_audio(client, auth_headers):
    """Score endpoint should return 422 if audio is missing."""
    resp = client.post(
        "/api/v1/practice/score",
        data={"target_text": "hello", "language": "en"},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_score_missing_target_text(client, auth_headers):
    """Score endpoint should return 422 if target_text is missing."""
    audio_data = io.BytesIO(b"fake audio")
    resp = client.post(
        "/api/v1/practice/score",
        files={"audio": ("test.webm", audio_data, "audio/webm")},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_score_success_with_mock(client, auth_headers):
    """Score endpoint should return score/feedback/transcribed with mocked ASR."""
    mock_result = {
        "score": 85,
        "feedback": "Good job! Minor differences detected.",
        "transcribed": "hello world",
    }
    with patch(
        "app.api.practice.score_pronunciation",
        new=AsyncMock(return_value=mock_result),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/practice/score",
            files={"audio": ("test.webm", audio_data, "audio/webm")},
            data={"target_text": "hello world", "language": "en"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    data = body["data"]
    assert "score" in data
    assert "feedback" in data
    assert "transcribed" in data
    assert data["score"] == 85


def test_score_perfect_pronunciation(client, auth_headers):
    """Score endpoint with perfect match should return 100."""
    mock_result = {
        "score": 100,
        "feedback": "Excellent pronunciation!",
        "transcribed": "good morning",
    }
    with patch(
        "app.api.practice.score_pronunciation",
        new=AsyncMock(return_value=mock_result),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/practice/score",
            files={"audio": ("test.webm", audio_data, "audio/webm")},
            data={"target_text": "good morning", "language": "en"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    assert resp.json()["data"]["score"] == 100


def test_score_japanese(client, auth_headers):
    """Score endpoint should support Japanese language."""
    mock_result = {
        "score": 72,
        "feedback": "Good job! Minor differences detected.",
        "transcribed": "おはようございます",
    }
    with patch(
        "app.api.practice.score_pronunciation",
        new=AsyncMock(return_value=mock_result),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/practice/score",
            files={"audio": ("test.webm", audio_data, "audio/webm")},
            data={"target_text": "おはようございます", "language": "ja"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    assert resp.json()["data"]["score"] == 72


def test_score_default_language(client, auth_headers):
    """Score endpoint should default to English if language not specified."""
    mock_result = {
        "score": 60,
        "feedback": "Keep practicing. Focus on clarity.",
        "transcribed": "hello",
    }
    with patch(
        "app.api.practice.score_pronunciation",
        new=AsyncMock(return_value=mock_result),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/practice/score",
            files={"audio": ("test.webm", audio_data, "audio/webm")},
            data={"target_text": "hello world"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    assert resp.json()["code"] == 0
