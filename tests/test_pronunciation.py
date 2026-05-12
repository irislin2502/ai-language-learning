"""Tests for /api/v1/pronunciation endpoints (Phase 6).

Tests use mock for _transcribe_audio to avoid requiring Whisper/OpenAI.
"""
import io
import pytest
from unittest.mock import patch, AsyncMock


# ---- /api/v1/pronunciation/score ----

def test_pronunciation_score_requires_auth(client):
    """Score endpoint requires authentication."""
    audio_data = io.BytesIO(b"fake audio")
    resp = client.post(
        "/api/v1/pronunciation/score",
        files={"audio": ("test.wav", audio_data, "audio/wav")},
        data={"target_text": "hello world", "language": "en"},
    )
    assert resp.status_code == 401


def test_pronunciation_score_missing_audio(client, auth_headers):
    """Score endpoint returns 422 if audio is missing."""
    resp = client.post(
        "/api/v1/pronunciation/score",
        data={"target_text": "hello", "language": "en"},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_pronunciation_score_missing_target_text(client, auth_headers):
    """Score endpoint returns 422 if target_text is missing."""
    audio_data = io.BytesIO(b"fake audio")
    resp = client.post(
        "/api/v1/pronunciation/score",
        files={"audio": ("test.wav", audio_data, "audio/wav")},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_pronunciation_score_perfect_match(client, auth_headers):
    """Perfect transcription should return similarity_score=100 and no error_tokens."""
    with patch(
        "app.api.pronunciation._transcribe_audio",
        new=AsyncMock(return_value="hello world"),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/pronunciation/score",
            files={"audio": ("test.wav", audio_data, "audio/wav")},
            data={"target_text": "hello world", "language": "en"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["similarity_score"] == 100
    assert data["transcription"] == "hello world"
    assert data["error_tokens"] == []
    assert "Excellent" in data["feedback"]


def test_pronunciation_score_partial_match(client, auth_headers):
    """Partial match should return intermediate score and error_tokens."""
    with patch(
        "app.api.pronunciation._transcribe_audio",
        new=AsyncMock(return_value="hello earth"),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/pronunciation/score",
            files={"audio": ("test.wav", audio_data, "audio/wav")},
            data={"target_text": "hello world", "language": "en"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    body = resp.json()
    data = body["data"]
    assert data["similarity_score"] < 100
    assert len(data["error_tokens"]) > 0
    # First error should mention 'world' / 'earth'
    error = data["error_tokens"][0]
    assert "expected" in error and "got" in error


def test_pronunciation_score_empty_transcription(client, auth_headers):
    """Empty transcription (ASR unavailable) returns score=0 and meaningful feedback."""
    with patch(
        "app.api.pronunciation._transcribe_audio",
        new=AsyncMock(return_value=""),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/pronunciation/score",
            files={"audio": ("test.wav", audio_data, "audio/wav")},
            data={"target_text": "good morning", "language": "en"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["similarity_score"] == 0
    assert data["transcription"] == ""
    assert "again" in data["feedback"].lower() or "try" in data["feedback"].lower()


def test_pronunciation_score_japanese(client, auth_headers):
    """Score endpoint should support Japanese language."""
    with patch(
        "app.api.pronunciation._transcribe_audio",
        new=AsyncMock(return_value="おはようございます"),
    ):
        audio_data = io.BytesIO(b"fake audio bytes")
        resp = client.post(
            "/api/v1/pronunciation/score",
            files={"audio": ("test.wav", audio_data, "audio/wav")},
            data={"target_text": "おはようございます", "language": "ja"},
            headers=auth_headers,
        )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["similarity_score"] == 100


# ---- /api/v1/pronunciation/sentences ----

def test_pronunciation_sentences_requires_auth(client):
    """Sentences endpoint requires authentication."""
    resp = client.get("/api/v1/pronunciation/sentences")
    assert resp.status_code == 401


def test_pronunciation_sentences_returns_list(client, auth_headers):
    """Sentences endpoint should return a list (may be empty)."""
    resp = client.get("/api/v1/pronunciation/sentences", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert "sentences" in body["data"]
    assert isinstance(body["data"]["sentences"], list)


def test_pronunciation_sentences_language_filter(client, auth_headers):
    """Sentences endpoint supports language filter."""
    resp = client.get(
        "/api/v1/pronunciation/sentences?language=ja", headers=auth_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
