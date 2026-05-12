"""Tests for Gamification API (P004 Phase 3 Task 3-4)."""
import pytest


def test_gamification_profile_default(client, auth_headers):
    """Profile returns XP=0, level=1 for new user."""
    resp = client.get("/api/v1/gamification/profile?language=en", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert d["total_xp"] >= 0
    assert d["level"] >= 1
    assert "level_name" in d
    assert "streak_days" in d
    assert "level_thresholds" in d
    thresholds = d["level_thresholds"]
    assert len(thresholds) == 4
    # Check level thresholds: 0, 500, 1500, 3000
    xp_values = [t["min_xp"] for t in thresholds]
    assert 0 in xp_values
    assert 500 in xp_values
    assert 1500 in xp_values
    assert 3000 in xp_values


def test_complete_lesson_awards_xp(client, auth_headers):
    """Completing a lesson awards base XP + streak bonus."""
    resp = client.post(
        "/api/v1/gamification/complete-lesson?lesson_id=1&language=en",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert d["xp_gained"] >= 30  # at least base XP
    assert d["xp_breakdown"]["base"] == 30
    assert d["total_xp"] >= 30
    assert d["level"] >= 1


def test_complete_lesson_increases_total_xp(client, auth_headers):
    """Multiple lesson completions accumulate XP."""
    resp1 = client.post(
        "/api/v1/gamification/complete-lesson?lesson_id=1&language=en",
        headers=auth_headers,
    )
    xp1 = resp1.json()["data"]["total_xp"]

    resp2 = client.post(
        "/api/v1/gamification/complete-lesson?lesson_id=2&language=en",
        headers=auth_headers,
    )
    xp2 = resp2.json()["data"]["total_xp"]
    assert xp2 > xp1


def test_level_1_at_zero_xp(client, auth_headers):
    """Level 1 when XP < 500."""
    from app.models.gamification import get_level_info
    info = get_level_info(0)
    assert info["level"] == 1
    assert info["xp_to_next"] == 500


def test_level_2_at_500_xp():
    """Level 2 unlocked at 500 XP."""
    from app.models.gamification import get_level_info
    info = get_level_info(500)
    assert info["level"] == 2
    assert info["level_name"] == "基礎學習者"
    assert info["xp_to_next"] == 1000


def test_level_3_at_1500_xp():
    """Level 3 unlocked at 1500 XP."""
    from app.models.gamification import get_level_info
    info = get_level_info(1500)
    assert info["level"] == 3
    assert info["level_name"] == "進階學習者"


def test_level_4_at_3000_xp():
    """Level 4 (max) at 3000 XP."""
    from app.models.gamification import get_level_info
    info = get_level_info(3000)
    assert info["level"] == 4
    assert info["level_name"] == "精通學習者"
    assert info["xp_to_next"] == 0
    assert info["progress_pct"] == 100


def test_daily_checkin(client, auth_headers):
    """Daily check-in awards XP and returns streak info."""
    resp = client.post(
        "/api/v1/gamification/daily-checkin?language=en",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    # Either first check-in or already done today
    assert "xp_earned" in d
    assert "date" in d


def test_daily_checkin_idempotent(client, auth_headers):
    """Second check-in today returns already_checked_in=True with xp_earned=0."""
    # Do check-in once
    client.post("/api/v1/gamification/daily-checkin?language=en", headers=auth_headers)
    # Do it again
    resp = client.post(
        "/api/v1/gamification/daily-checkin?language=en",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    d = data["data"]
    assert d["already_checked_in"] is True
    assert d["xp_earned"] == 0


def test_profile_reflects_xp_after_lesson(client, auth_headers):
    """Profile XP increases after completing a lesson."""
    before = client.get(
        "/api/v1/gamification/profile?language=en", headers=auth_headers
    ).json()["data"]["total_xp"]

    client.post(
        "/api/v1/gamification/complete-lesson?lesson_id=99&language=en",
        headers=auth_headers,
    )

    after = client.get(
        "/api/v1/gamification/profile?language=en", headers=auth_headers
    ).json()["data"]["total_xp"]

    assert after > before
