"""Pronunciation scoring API (Phase 6).

Endpoints:
    POST /pronunciation/score    — upload audio + target text, returns transcription,
                                   similarity_score, error_tokens, feedback
    GET  /pronunciation/sentences — list sentences suitable for pronunciation practice
"""
import difflib
import io
import os
import asyncio
import tempfile
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.sentence import Sentence
from app.api.auth import get_current_user

router = APIRouter()


def _compute_error_tokens(target: str, transcribed: str) -> list[dict]:
    """Return list of error tokens with type (insert/delete/replace)."""
    target_words = target.lower().split()
    trans_words = transcribed.lower().split()
    matcher = difflib.SequenceMatcher(None, target_words, trans_words)
    errors = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        errors.append({
            "type": tag,
            "expected": " ".join(target_words[i1:i2]),
            "got": " ".join(trans_words[j1:j2]),
        })
    return errors


def _build_feedback(score: int, error_tokens: list[dict]) -> str:
    if score >= 90:
        return "Excellent pronunciation! Keep it up."
    elif score >= 70:
        specific = ""
        if error_tokens:
            first = error_tokens[0]
            if first["expected"]:
                specific = f" Focus on: \"{first['expected']}\"."
        return f"Good job! Minor differences detected.{specific}"
    elif score >= 50:
        return "Keep practicing. Listen to the native audio and try again."
    else:
        return "Try again. Listen carefully to each word before recording."


async def _transcribe_audio(audio_path: str, language: str) -> str:
    """Transcribe audio using local Whisper or OpenAI API, fallback to empty string."""
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        # Use OpenAI Whisper API
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=openai_key)
            with open(audio_path, "rb") as f:
                lang_code = {"ja": "ja", "ko": "ko"}.get(language, "en")
                response = await client.audio.transcriptions.create(
                    model="whisper-1",
                    file=f,
                    language=lang_code,
                )
            return response.text.strip()
        except Exception:
            pass
    # Try local whisper model
    try:
        import whisper
        loop = asyncio.get_running_loop()

        def _run():
            model = whisper.load_model("base")
            lang_code = {"ja": "ja", "ko": "ko"}.get(language, "en")
            result = model.transcribe(audio_path, language=lang_code)
            return result.get("text", "").strip()

        return await loop.run_in_executor(None, _run)
    except ImportError:
        pass
    # No ASR available — return empty string
    return ""


@router.post("/score")
async def pronunciation_score(
    audio: UploadFile = File(...),
    target_text: str = Form(...),
    language: str = Form("en"),
    current_user: User = Depends(get_current_user),
):
    """Score pronunciation: audio → transcription → similarity + error tokens."""
    audio_bytes = await audio.read()
    suffix = ".wav" if audio.filename and audio.filename.endswith(".wav") else ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name

    try:
        transcription = await _transcribe_audio(tmp_path, language)
    finally:
        os.unlink(tmp_path)

    target_clean = target_text.strip()
    trans_clean = transcription.strip()
    ratio = difflib.SequenceMatcher(
        None, target_clean.lower(), trans_clean.lower()
    ).ratio()
    similarity_score = int(ratio * 100)
    error_tokens = _compute_error_tokens(target_clean, trans_clean)
    feedback = _build_feedback(similarity_score, error_tokens)

    return {
        "code": 0,
        "data": {
            "transcription": transcription,
            "similarity_score": similarity_score,
            "error_tokens": error_tokens,
            "feedback": feedback,
        },
        "message": "ok",
    }


@router.get("/sentences")
def list_pronunciation_sentences(
    language: str = "en",
    level: Optional[str] = None,
    limit: int = Query(default=20, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List sentences suitable for pronunciation practice."""
    query = db.query(Sentence).filter(
        Sentence.language == language,
        Sentence.tags.ilike("%pronunciation%"),
    )
    if level:
        query = query.filter(Sentence.level == level)
    sentences = query.limit(limit).all()

    return {
        "code": 0,
        "data": {
            "sentences": [
                {
                    "id": s.id,
                    "language": s.language,
                    "level": s.level,
                    "text": s.text,
                    "reading": s.reading,
                    "translation_zh": s.translation_zh,
                }
                for s in sentences
            ],
            "total": len(sentences),
        },
        "message": "ok",
    }
