"""AI Conversation Practice API.

Endpoints:
    POST /conversation/start   — Start a new conversation session
    POST /conversation/message — Send a message and get AI reply
    GET  /conversation/history — List user's conversation sessions
    GET  /conversation/{id}    — Get session detail with messages
"""
import os
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.database import get_db
from app.models.conversation import ConversationSession, ConversationMessage
from app.models.user import User
from app.api.auth import get_current_user

router = APIRouter()

# Rate limiter: key by authenticated user ID to prevent per-account abuse
def _get_user_id(request: Request) -> str:
    """Extract user ID from request state (set by get_current_user dependency)."""
    user = getattr(request.state, "rate_limit_user", None)
    if user:
        return f"user:{user}"
    # Fall back to IP if user not yet resolved
    return get_remote_address(request)

limiter = Limiter(key_func=_get_user_id)

# System prompts by language and level
SYSTEM_PROMPTS = {
    "en": {
        "default": (
            "You are a friendly English conversation partner helping a language learner practice. "
            "Keep your responses natural but not too long (2-4 sentences). "
            "Gently correct grammar mistakes by rephrasing naturally in your response. "
            "If the user seems stuck, ask a simple follow-up question."
        ),
        "A1": (
            "You are a patient English tutor for beginners (A1 level). "
            "Use only simple words and short sentences. "
            "Speak slowly and clearly. "
            "Encourage the learner and correct mistakes kindly. "
            "Keep responses to 1-2 short sentences."
        ),
        "A2": (
            "You are a friendly English tutor for elementary learners (A2 level). "
            "Use simple vocabulary and common phrases. "
            "Keep responses short (2-3 sentences). "
            "Correct major grammar errors naturally by repeating correctly in your reply."
        ),
        "B1": (
            "You are an engaging English conversation partner for intermediate learners (B1 level). "
            "Use everyday vocabulary and idioms occasionally. "
            "Keep responses conversational (2-4 sentences). "
            "Correct errors subtly by reformulating."
        ),
        "B2": (
            "You are an English conversation partner for upper-intermediate learners (B2 level). "
            "Use natural language including idioms and phrasal verbs. "
            "Engage in substantive discussions. Keep responses 3-5 sentences."
        ),
    },
    "ja": {
        "default": (
            "あなたは日本語学習者の会話練習パートナーです。"
            "自然な日本語で話してください。文法ミスは自然な形で優しく訂正してください。"
            "返答は2〜4文程度に収めてください。"
        ),
        "N5": (
            "あなたはN5レベルの日本語学習者のチューターです。"
            "簡単な言葉と短い文を使ってください。"
            "ひらがなとカタカナを主に使い、漢字は少なくしてください。"
            "1〜2文で返答してください。"
        ),
        "N4": (
            "あなたはN4レベルの日本語学習者と会話しています。"
            "基本的な語彙と文法を使ってください。"
            "2〜3文で返答してください。"
        ),
        "N3": (
            "あなたはN3レベルの日本語学習者と会話しています。"
            "自然な日本語を使い、適度な語彙を使ってください。"
            "2〜4文で返答してください。"
        ),
    },
    "ko": {
        "default": (
            "당신은 한국어 학습자의 대화 연습 파트너입니다. "
            "자연스러운 한국어로 대화하세요. 문법 오류는 자연스럽게 수정해주세요. "
            "2~4문장으로 답변해주세요."
        ),
    },
}

TOPICS = {
    "en": {
        "daily_life": "Talk about daily routines, hobbies, and everyday activities.",
        "travel": "Discuss travel experiences, destinations, and trip planning.",
        "food": "Talk about food preferences, recipes, and restaurants.",
        "work": "Discuss work, careers, and professional topics.",
        "culture": "Explore cultural differences and traditions.",
        "free": "Free conversation on any topic the user chooses.",
    },
    "ja": {
        "daily_life": "日常生活、趣味、日々の活動について話しましょう。",
        "travel": "旅行の経験、目的地、旅の計画について話しましょう。",
        "food": "食べ物の好み、レシピ、レストランについて話しましょう。",
        "free": "何でも自由に話しましょう。",
    },
    "ko": {
        "daily_life": "일상생활, 취미, 일상 활동에 대해 이야기해요.",
        "free": "자유롭게 이야기해요.",
    },
}


_FALLBACK_REPLIES: dict = {
    "en": (
        "That's great! Keep practicing and you'll improve. "
        "(Note: AI conversation is currently unavailable — please configure COPILOT_API_KEY or OPENAI_API_KEY in the backend .env file to enable real AI responses.)"
    ),
    "ja": (
        "よく頑張りました！練習を続けてください。"
        "（注：現在 AI 会話が利用できません。バックエンドの .env ファイルに API キーを設定してください。）"
    ),
    "ko": (
        "잘 하셨어요! 계속 연습하세요. "
        "（참고: 현재 AI 대화를 사용할 수 없습니다. 백엔드 .env 파일에 API 키를 설정하세요.）"
    ),
    "zh": (
        "做得很好！繼續練習吧。"
        "（注意：AI 對話目前無法使用，請在後端 .env 設定 COPILOT_API_KEY 或 OPENAI_API_KEY 以啟用真實 AI 回覆。）"
    ),
}


def _get_llm_reply(messages: List[dict], language: str = "en") -> str:
    """Call LLM API and return the assistant's reply text."""
    try:
        from openai import OpenAI
        # Try multiple API key sources
        api_key = (
            os.environ.get("ANTHROPIC_API_KEY")
            or os.environ.get("OPENAI_API_KEY")
            or os.environ.get("COPILOT_API_KEY")
        )
        # If no API key configured, return a graceful fallback instead of 503
        if not api_key:
            return _FALLBACK_REPLIES.get(language, _FALLBACK_REPLIES["en"])

        base_url = os.environ.get("LLM_BASE_URL", "https://api.githubcopilot.com")
        model = os.environ.get("CONVERSATION_MODEL", "claude-haiku-4-5")

        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=300,
            temperature=0.8,
        )
        return response.choices[0].message.content or ""
    except Exception as e:
        # Fallback: return a polite error message that doesn't break tests
        raise HTTPException(status_code=503, detail=f"AI service unavailable: {str(e)}")


def _build_system_prompt(language: str, level: Optional[str], topic: Optional[str]) -> str:
    """Build the system prompt for the conversation."""
    lang_prompts = SYSTEM_PROMPTS.get(language, SYSTEM_PROMPTS["en"])
    base_prompt = lang_prompts.get(level or "default", lang_prompts["default"])

    if topic and topic != "free":
        lang_topics = TOPICS.get(language, TOPICS["en"])
        topic_desc = lang_topics.get(topic, "")
        if topic_desc:
            base_prompt += f" Topic: {topic_desc}"

    return base_prompt


# ─── Request / Response models ─────────────────────────────────────────────

class StartConversationRequest(BaseModel):
    language: str = "en"
    topic: Optional[str] = "free"
    level: Optional[str] = None


class SendMessageRequest(BaseModel):
    session_id: int
    content: str


# ─── Endpoints ──────────────────────────────────────────────────────────────

@router.post("/conversation/start")
@limiter.limit("20/minute")
def start_conversation(
    request: Request,
    req: StartConversationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    request.state.rate_limit_user = current_user.id
    """Create a new AI conversation session and return initial AI greeting."""
    system_prompt = _build_system_prompt(req.language, req.level, req.topic)

    session = ConversationSession(
        user_id=current_user.id,
        language=req.language,
        topic=req.topic,
        level=req.level,
        system_prompt=system_prompt,
        status="active",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Generate AI greeting
    greeting_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "Hello, I'd like to practice."},
    ]
    ai_greeting = _get_llm_reply(greeting_messages, req.language)

    # Save greeting message
    msg = ConversationMessage(
        session_id=session.id,
        role="assistant",
        content=ai_greeting,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return {
        "code": 0,
        "data": {
            "session_id": session.id,
            "language": session.language,
            "topic": session.topic,
            "level": session.level,
            "greeting": ai_greeting,
            "created_at": session.created_at.isoformat(),
        },
        "message": "ok",
    }


@router.post("/conversation/message")
@limiter.limit("20/minute")
def send_message(
    request: Request,
    req: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    request.state.rate_limit_user = current_user.id
    """Send a user message and receive AI reply."""
    session = db.query(ConversationSession).filter(
        ConversationSession.id == req.session_id,
        ConversationSession.user_id == current_user.id,
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != "active":
        raise HTTPException(status_code=400, detail="Session is not active")

    if not req.content.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty")

    # Save user message
    user_msg = ConversationMessage(
        session_id=session.id,
        role="user",
        content=req.content.strip(),
    )
    db.add(user_msg)
    db.commit()

    # Build message history for LLM
    history = db.query(ConversationMessage).filter(
        ConversationMessage.session_id == session.id
    ).order_by(ConversationMessage.created_at).all()

    llm_messages = [{"role": "system", "content": session.system_prompt or ""}]
    for h in history:
        llm_messages.append({"role": h.role, "content": h.content})

    # Get AI reply
    ai_reply = _get_llm_reply(llm_messages, session.language)

    # Save AI reply
    ai_msg = ConversationMessage(
        session_id=session.id,
        role="assistant",
        content=ai_reply,
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    # Update session timestamp
    session.updated_at = datetime.utcnow()
    db.commit()

    return {
        "code": 0,
        "data": {
            "session_id": session.id,
            "user_message": req.content.strip(),
            "ai_reply": ai_reply,
            "message_count": len(history) + 1,
        },
        "message": "ok",
    }


@router.get("/conversation/history")
def get_conversation_history(
    language: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List user's conversation sessions."""
    query = db.query(ConversationSession).filter(
        ConversationSession.user_id == current_user.id
    )
    if language:
        query = query.filter(ConversationSession.language == language)

    total = query.count()
    sessions = query.order_by(ConversationSession.updated_at.desc()).offset(
        (page - 1) * limit
    ).limit(limit).all()

    result = []
    for s in sessions:
        msg_count = db.query(ConversationMessage).filter(
            ConversationMessage.session_id == s.id
        ).count()
        result.append({
            "id": s.id,
            "language": s.language,
            "topic": s.topic,
            "level": s.level,
            "status": s.status,
            "message_count": msg_count,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat() if s.updated_at else s.created_at.isoformat(),
        })

    return {
        "code": 0,
        "data": {"sessions": result, "total": total, "page": page, "limit": limit},
        "message": "ok",
    }


@router.get("/conversation/{session_id}")
def get_conversation(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a conversation session with all messages."""
    session = db.query(ConversationSession).filter(
        ConversationSession.id == session_id,
        ConversationSession.user_id == current_user.id,
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = db.query(ConversationMessage).filter(
        ConversationMessage.session_id == session_id
    ).order_by(ConversationMessage.created_at).all()

    return {
        "code": 0,
        "data": {
            "id": session.id,
            "language": session.language,
            "topic": session.topic,
            "level": session.level,
            "status": session.status,
            "created_at": session.created_at.isoformat(),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ],
        },
        "message": "ok",
    }
