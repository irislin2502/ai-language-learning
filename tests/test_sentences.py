"""Tests for Sentence SRS API (P004 Phase 3)."""
import pytest


def test_list_sentences_en(client, auth_headers):
    resp = client.get("/api/v1/sentences?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    sentences = data["data"]["sentences"]
    assert len(sentences) > 0
    for s in sentences:
        assert s["language"] == "en"
        assert "text" in s
        assert "translation_zh" in s


def test_list_sentences_ja(client, auth_headers):
    resp = client.get("/api/v1/sentences?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    sentences = resp.json()["data"]["sentences"]
    assert len(sentences) > 0
    for s in sentences:
        assert s["language"] == "ja"


def test_list_sentences_filter_level(client, auth_headers):
    resp = client.get("/api/v1/sentences?language=en&level=A1", headers=auth_headers)
    assert resp.status_code == 200
    sentences = resp.json()["data"]["sentences"]
    for s in sentences:
        assert s["level"] == "A1"


def test_list_sentences_search(client, auth_headers):
    resp = client.get("/api/v1/sentences?language=en&q=coffee", headers=auth_headers)
    assert resp.status_code == 200
    sentences = resp.json()["data"]["sentences"]
    assert len(sentences) >= 1
    assert any("coffee" in s["text"].lower() for s in sentences)


def test_get_sentence_detail(client, auth_headers):
    resp = client.get("/api/v1/sentences?language=en&limit=1", headers=auth_headers)
    first_id = resp.json()["data"]["sentences"][0]["id"]

    resp2 = client.get(f"/api/v1/sentences/{first_id}", headers=auth_headers)
    assert resp2.status_code == 200
    s = resp2.json()["data"]
    assert s["id"] == first_id
    assert "text" in s


def test_get_sentence_404(client, auth_headers):
    resp = client.get("/api/v1/sentences/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_get_review_queue(client, auth_headers):
    resp = client.get("/api/v1/sentences/review?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "sentences" in data
    assert len(data["sentences"]) > 0


def test_add_sentences_to_srs(client, auth_headers):
    # Get some sentence IDs
    list_resp = client.get("/api/v1/sentences?language=ja", headers=auth_headers)
    ids = [s["id"] for s in list_resp.json()["data"]["sentences"][:3]]

    resp = client.post("/api/v1/sentences/add", json={"sentence_ids": ids}, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["added"] + data["skipped"] == len(ids)


def test_submit_review(client, auth_headers):
    # Get a sentence from the review queue
    queue_resp = client.get("/api/v1/sentences/review?language=en", headers=auth_headers)
    sentences = queue_resp.json()["data"]["sentences"]
    assert len(sentences) > 0
    sid = sentences[0]["id"]

    # Submit a "good" review (quality=4)
    resp = client.post(
        "/api/v1/sentences/review",
        json={"sentence_id": sid, "quality": 4},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["sentence_id"] == sid
    assert "new_interval" in data
    assert data["new_interval"] >= 1
    assert "status" in data


def test_submit_review_again_resets(client, auth_headers):
    """Quality=0 (Again) should reset interval to 1."""
    queue_resp = client.get("/api/v1/sentences/review?language=en", headers=auth_headers)
    sid = queue_resp.json()["data"]["sentences"][0]["id"]

    resp = client.post(
        "/api/v1/sentences/review",
        json={"sentence_id": sid, "quality": 0},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["new_interval"] == 1


def test_mastered_after_repeated_good_reviews(client, auth_headers):
    """After 5+ good reviews, status should eventually become 'mastered'."""
    queue_resp = client.get("/api/v1/sentences/review?language=en", headers=auth_headers)
    sid = queue_resp.json()["data"]["sentences"][0]["id"]

    status = "new"
    for _ in range(8):
        resp = client.post(
            "/api/v1/sentences/review",
            json={"sentence_id": sid, "quality": 5},
            headers=auth_headers,
        )
        status = resp.json()["data"]["status"]
    assert status == "mastered"
