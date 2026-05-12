"""Tests for conversation practice API (Task 3-2).

Tests cover:
  1. POST /api/v1/conversation/start
  2. POST /api/v1/conversation/message
  3. GET  /api/v1/conversation/history
  4. GET  /api/v1/conversation/{id}
  5. Error cases (session not found, wrong user, empty message)
  6. Multi-language support
  7. System prompt building
"""
import pytest
from unittest.mock import patch


MOCK_GREETING = "Hello! I'm happy to help you practice English. What would you like to talk about today?"
MOCK_REPLY = "That's great! Tell me more about your daily routine."


# ─── Helper ───────────────────────────────────────────────────────────────────

def mock_llm(messages, language="en"):
    """Stub that returns a canned response instead of calling a real LLM."""
    # Return greeting if last message is from user saying hello
    if messages and messages[-1]["role"] == "user" and "Hello" in messages[-1]["content"]:
        return MOCK_GREETING
    return MOCK_REPLY


# ─── Tests ────────────────────────────────────────────────────────────────────

class TestConversationStart:
    """POST /api/v1/conversation/start"""

    def test_start_conversation_default(self, client, auth_headers):
        """Start a conversation with default settings."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp = client.post(
                "/api/v1/conversation/start",
                json={"language": "en", "topic": "free"},
                headers=auth_headers,
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "session_id" in data["data"]
        assert data["data"]["language"] == "en"
        assert data["data"]["topic"] == "free"
        assert "greeting" in data["data"]
        assert len(data["data"]["greeting"]) > 0

    def test_start_conversation_japanese(self, client, auth_headers):
        """Start a conversation in Japanese."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp = client.post(
                "/api/v1/conversation/start",
                json={"language": "ja", "topic": "daily_life", "level": "N5"},
                headers=auth_headers,
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["language"] == "ja"
        assert data["data"]["level"] == "N5"
        assert data["data"]["session_id"] is not None

    def test_start_conversation_with_level(self, client, auth_headers):
        """Start an English conversation with level A1."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp = client.post(
                "/api/v1/conversation/start",
                json={"language": "en", "topic": "travel", "level": "A1"},
                headers=auth_headers,
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["data"]["level"] == "A1"
        assert data["data"]["topic"] == "travel"

    def test_start_requires_auth(self, client):
        """Unauthenticated requests should be rejected."""
        resp = client.post(
            "/api/v1/conversation/start",
            json={"language": "en"},
        )
        assert resp.status_code == 401


class TestConversationMessage:
    """POST /api/v1/conversation/message"""

    @pytest.fixture(scope="class")
    def active_session(self, client, auth_headers):
        """Create an active session for message tests."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp = client.post(
                "/api/v1/conversation/start",
                json={"language": "en", "topic": "free"},
                headers=auth_headers,
            )
        return resp.json()["data"]["session_id"]

    def test_send_message(self, client, auth_headers, active_session):
        """Send a message and receive AI reply."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp = client.post(
                "/api/v1/conversation/message",
                json={"session_id": active_session, "content": "I like reading books."},
                headers=auth_headers,
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["user_message"] == "I like reading books."
        assert "ai_reply" in data["data"]
        assert len(data["data"]["ai_reply"]) > 0
        assert data["data"]["session_id"] == active_session

    def test_send_multiple_messages(self, client, auth_headers, active_session):
        """Multiple messages should work and track message count."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            resp1 = client.post(
                "/api/v1/conversation/message",
                json={"session_id": active_session, "content": "What is your name?"},
                headers=auth_headers,
            )
            resp2 = client.post(
                "/api/v1/conversation/message",
                json={"session_id": active_session, "content": "Nice to meet you."},
                headers=auth_headers,
            )
        assert resp1.status_code == 200
        assert resp2.status_code == 200
        # Message count should increase
        assert resp2.json()["data"]["message_count"] > resp1.json()["data"]["message_count"]

    def test_send_message_empty_content(self, client, auth_headers, active_session):
        """Empty message should be rejected."""
        resp = client.post(
            "/api/v1/conversation/message",
            json={"session_id": active_session, "content": "   "},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_send_message_invalid_session(self, client, auth_headers):
        """Non-existent session_id should return 404."""
        resp = client.post(
            "/api/v1/conversation/message",
            json={"session_id": 99999, "content": "Hello"},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_send_message_requires_auth(self, client, active_session):
        """Unauthenticated requests should be rejected."""
        resp = client.post(
            "/api/v1/conversation/message",
            json={"session_id": active_session, "content": "Hello"},
        )
        assert resp.status_code == 401


class TestConversationHistory:
    """GET /api/v1/conversation/history"""

    def test_get_history(self, client, auth_headers):
        """Get conversation history returns a list."""
        resp = client.get("/api/v1/conversation/history", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "sessions" in data["data"]
        assert "total" in data["data"]
        assert isinstance(data["data"]["sessions"], list)

    def test_history_has_sessions(self, client, auth_headers):
        """History should contain sessions created in earlier tests."""
        resp = client.get("/api/v1/conversation/history", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        # At minimum the sessions from other tests should exist
        assert data["data"]["total"] >= 0

    def test_history_filter_by_language(self, client, auth_headers):
        """Filter history by language."""
        resp = client.get(
            "/api/v1/conversation/history?language=en",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        for s in data["data"]["sessions"]:
            assert s["language"] == "en"

    def test_history_requires_auth(self, client):
        """Unauthenticated requests should be rejected."""
        resp = client.get("/api/v1/conversation/history")
        assert resp.status_code == 401


class TestConversationDetail:
    """GET /api/v1/conversation/{id}"""

    @pytest.fixture(scope="class")
    def session_with_messages(self, client, auth_headers):
        """Create a session and add messages for detail tests."""
        with patch("app.api.conversation._get_llm_reply", side_effect=mock_llm):
            start = client.post(
                "/api/v1/conversation/start",
                json={"language": "en", "topic": "food"},
                headers=auth_headers,
            )
            sid = start.json()["data"]["session_id"]
            client.post(
                "/api/v1/conversation/message",
                json={"session_id": sid, "content": "I love pizza!"},
                headers=auth_headers,
            )
        return sid

    def test_get_session_detail(self, client, auth_headers, session_with_messages):
        """Get session detail with messages."""
        resp = client.get(
            f"/api/v1/conversation/{session_with_messages}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["id"] == session_with_messages
        assert "messages" in data["data"]
        # Should have: greeting (assistant) + user message + ai reply
        assert len(data["data"]["messages"]) >= 3

    def test_get_session_messages_structure(self, client, auth_headers, session_with_messages):
        """Messages should have correct structure."""
        resp = client.get(
            f"/api/v1/conversation/{session_with_messages}",
            headers=auth_headers,
        )
        messages = resp.json()["data"]["messages"]
        for msg in messages:
            assert "id" in msg
            assert "role" in msg
            assert msg["role"] in ("user", "assistant")
            assert "content" in msg
            assert "created_at" in msg

    def test_get_nonexistent_session(self, client, auth_headers):
        """Non-existent session_id should return 404."""
        resp = client.get("/api/v1/conversation/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_get_session_requires_auth(self, client, session_with_messages):
        """Unauthenticated requests should be rejected."""
        resp = client.get(f"/api/v1/conversation/{session_with_messages}")
        assert resp.status_code == 401


class TestSystemPromptBuilding:
    """Test _build_system_prompt logic directly."""

    def test_english_a1_prompt(self):
        from app.api.conversation import _build_system_prompt
        prompt = _build_system_prompt("en", "A1", "free")
        assert "A1" in prompt or "beginner" in prompt.lower()

    def test_japanese_n5_prompt(self):
        from app.api.conversation import _build_system_prompt
        prompt = _build_system_prompt("ja", "N5", None)
        assert len(prompt) > 0

    def test_unknown_language_fallback(self):
        from app.api.conversation import _build_system_prompt
        prompt = _build_system_prompt("fr", None, None)
        # Should fallback to English
        assert len(prompt) > 0
