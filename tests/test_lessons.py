"""Tests for /api/v1/lessons endpoints, focusing on POST /lessons/{id}/complete."""
import pytest


# ── Auth guard ────────────────────────────────────────────────────────────────

def test_get_courses_requires_auth(client):
    resp = client.get("/api/v1/courses")
    assert resp.status_code == 401


def test_complete_requires_auth(client):
    resp = client.post("/api/v1/lessons/1/complete")
    assert resp.status_code == 401


# ── Course & lesson listing ───────────────────────────────────────────────────

def test_get_courses_english(client, auth_headers):
    resp = client.get("/api/v1/courses?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)
    if data["data"]:
        c = data["data"][0]
        assert "id" in c
        assert "title" in c
        assert "lesson_count" in c
        assert "completed_count" in c
        assert "progress_pct" in c


def test_get_courses_japanese(client, auth_headers):
    resp = client.get("/api/v1/courses?language=ja", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)


def test_get_course_lessons(client, auth_headers):
    # Get a valid course id first
    resp = client.get("/api/v1/courses?language=en", headers=auth_headers)
    courses = resp.json()["data"]
    if not courses:
        pytest.skip("No courses in DB")
    course_id = courses[0]["id"]

    resp = client.get(f"/api/v1/courses/{course_id}/lessons", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)
    if data["data"]:
        lesson = data["data"][0]
        assert "id" in lesson
        assert "title" in lesson
        assert "completed" in lesson


def test_get_lesson_detail(client, auth_headers):
    resp = client.get("/api/v1/courses?language=en", headers=auth_headers)
    courses = resp.json()["data"]
    if not courses:
        pytest.skip("No courses in DB")
    course_id = courses[0]["id"]
    resp2 = client.get(f"/api/v1/courses/{course_id}/lessons", headers=auth_headers)
    lessons = resp2.json()["data"]
    if not lessons:
        pytest.skip("No lessons in DB")
    lesson_id = lessons[0]["id"]

    resp3 = client.get(f"/api/v1/lessons/{lesson_id}", headers=auth_headers)
    assert resp3.status_code == 200
    data = resp3.json()
    assert data["code"] == 0
    d = data["data"]
    assert d["id"] == lesson_id
    assert "title" in d
    assert "type" in d
    assert "content" in d
    assert "completed" in d


def test_get_lesson_not_found(client, auth_headers):
    resp = client.get("/api/v1/lessons/999999", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 404


# ── POST /lessons/{id}/complete ───────────────────────────────────────────────

def _get_first_lesson_id(client, auth_headers, language="en"):
    resp = client.get(f"/api/v1/courses?language={language}", headers=auth_headers)
    courses = resp.json()["data"]
    if not courses:
        return None, None
    course_id = courses[0]["id"]
    resp2 = client.get(f"/api/v1/courses/{course_id}/lessons", headers=auth_headers)
    lessons = resp2.json()["data"]
    if not lessons:
        return None, None
    return lessons[0]["id"], course_id


def test_complete_lesson_success(client, auth_headers):
    lesson_id, course_id = _get_first_lesson_id(client, auth_headers)
    if lesson_id is None:
        pytest.skip("No lessons in DB")

    resp = client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert d["lesson_id"] == lesson_id
    assert d["course_id"] == course_id
    assert "course_completed_count" in d
    assert "course_total" in d
    assert "course_progress_pct" in d
    assert d["course_completed_count"] >= 1
    assert 0 <= d["course_progress_pct"] <= 100


def test_complete_lesson_idempotent(client, auth_headers):
    """Completing the same lesson twice must not raise an error (idempotent)."""
    lesson_id, _ = _get_first_lesson_id(client, auth_headers)
    if lesson_id is None:
        pytest.skip("No lessons in DB")

    resp1 = client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)
    resp2 = client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)
    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json()["code"] == 0
    assert resp2.json()["code"] == 0
    # completed_count must be the same both times
    assert resp1.json()["data"]["course_completed_count"] == resp2.json()["data"]["course_completed_count"]


def test_complete_lesson_updates_get_lesson(client, auth_headers):
    """After completing, GET /lessons/{id} should show completed=true."""
    lesson_id, _ = _get_first_lesson_id(client, auth_headers)
    if lesson_id is None:
        pytest.skip("No lessons in DB")

    client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)
    resp = client.get(f"/api/v1/lessons/{lesson_id}", headers=auth_headers)
    data = resp.json()
    assert data["code"] == 0
    assert data["data"]["completed"] is True


def test_complete_lesson_updates_course_listing(client, auth_headers):
    """After completing, courses list should reflect higher completed_count."""
    lesson_id, course_id = _get_first_lesson_id(client, auth_headers)
    if lesson_id is None:
        pytest.skip("No lessons in DB")

    # complete the lesson
    client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)

    # verify courses list
    resp = client.get("/api/v1/courses?language=en", headers=auth_headers)
    courses = resp.json()["data"]
    course = next((c for c in courses if c["id"] == course_id), None)
    assert course is not None
    assert course["completed_count"] >= 1
    assert course["progress_pct"] >= 1


def test_complete_lesson_not_found(client, auth_headers):
    resp = client.post("/api/v1/lessons/999999/complete", headers=auth_headers)
    assert resp.status_code == 404


def test_complete_lesson_progress_pct_range(client, auth_headers):
    """progress_pct must be between 0 and 100 inclusive."""
    lesson_id, _ = _get_first_lesson_id(client, auth_headers)
    if lesson_id is None:
        pytest.skip("No lessons in DB")

    resp = client.post(f"/api/v1/lessons/{lesson_id}/complete", headers=auth_headers)
    pct = resp.json()["data"]["course_progress_pct"]
    assert 0 <= pct <= 100
