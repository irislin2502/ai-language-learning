import edge_tts
import asyncio
import hashlib
import os

AUDIO_DIR = os.getenv("AUDIO_DIR", "./audio_cache")

VOICES = {
    "en": "en-US-JennyNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "ko-m": "ko-KR-InJoonNeural",
}

async def generate_tts(text: str, language: str) -> str:
    os.makedirs(AUDIO_DIR, exist_ok=True)
    voice = VOICES.get(language, VOICES["en"])
    key = hashlib.md5(f"{language}:{text}".encode()).hexdigest()
    output_path = os.path.join(AUDIO_DIR, f"{key}.mp3")
    if os.path.exists(output_path):
        return output_path
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)
    return output_path
