from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import os, tempfile, asyncio
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.api.auth import get_current_user
from app.services.tts import generate_tts
from app.services.asr import score_pronunciation

router = APIRouter()

class TTSRequest(BaseModel):
    text: str
    language: str = "en"

@router.post("/tts")
async def tts(req: TTSRequest, current_user: User = Depends(get_current_user)):
    audio_path = await generate_tts(req.text, req.language)
    return FileResponse(audio_path, media_type="audio/mpeg")

@router.post("/score")
async def score(
    audio: UploadFile = File(...),
    target_text: str = Form(...),
    language: str = Form("en"),
    current_user: User = Depends(get_current_user)
):
    audio_bytes = await audio.read()
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name
    try:
        result = await score_pronunciation(tmp_path, target_text, language)
    finally:
        os.unlink(tmp_path)
    return {"code": 0, "data": result, "message": "ok"}
