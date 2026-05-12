import asyncio
import difflib

_whisper_model = None

def get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        import whisper
        _whisper_model = whisper.load_model("base")
    return _whisper_model

async def score_pronunciation(audio_path: str, target_text: str, language: str) -> dict:
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, _run_whisper, audio_path, language)
    transcribed = result.get("text", "").strip()
    
    # Calculate similarity score
    target_clean = target_text.lower().strip()
    trans_clean = transcribed.lower().strip()
    ratio = difflib.SequenceMatcher(None, target_clean, trans_clean).ratio()
    score = int(ratio * 100)
    
    if score >= 90:
        feedback = "Excellent pronunciation!"
    elif score >= 70:
        feedback = "Good job! Minor differences detected."
    elif score >= 50:
        feedback = "Keep practicing. Focus on clarity."
    else:
        feedback = "Try again. Listen to the native audio first."
    
    return {"score": score, "feedback": feedback, "transcribed": transcribed}

def _run_whisper(audio_path: str, language: str):
    model = get_whisper_model()
    lang_code = "ja" if language == "ja" else "en"
    return model.transcribe(audio_path, language=lang_code)
