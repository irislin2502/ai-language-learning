"""Tests for /api/v1/vocab endpoints."""
import pytest


def test_get_words_requires_auth(client):
    resp = client.get("/api/v1/vocab/words")
    assert resp.status_code == 401


def test_get_words_english(client, auth_headers):
    resp = client.get("/api/v1/vocab/words?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "words" in data["data"]
    assert "total" in data["data"]


def test_get_words_japanese(client, auth_headers):
    resp = client.get("/api/v1/vocab/words?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0


def test_get_words_pagination(client, auth_headers):
    resp = client.get("/api/v1/vocab/words?language=en&page=1&limit=5", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"]["limit"] == 5
    assert len(data["data"]["words"]) <= 5


def test_get_words_filter_by_level(client, auth_headers):
    resp = client.get("/api/v1/vocab/words?language=en&level=A1", headers=auth_headers)
    assert resp.status_code == 200


def test_get_words_search(client, auth_headers):
    resp = client.get("/api/v1/vocab/words?language=en&q=hello", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0


def test_get_review_queue(client, auth_headers):
    resp = client.get("/api/v1/vocab/review?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)


def test_submit_review(client, auth_headers):
    # First get a word to review
    queue_resp = client.get("/api/v1/vocab/review?language=en&limit=1", headers=auth_headers)
    queue = queue_resp.json()["data"]
    if queue:
        word_id = queue[0]["word_id"]
        resp = client.post("/api/v1/vocab/review", json={"word_id": word_id, "quality": 4}, headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "next_review" in data["data"]


def test_srs_add_words(client, auth_headers):
    resp = client.post("/api/v1/vocab/srs-add", json={"words": [], "language": "en"}, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
