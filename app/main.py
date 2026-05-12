from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os
from slowapi import Limiter
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded

from app.database import Base, engine
from app.api import auth, vocab, lessons, practice, progress
from app.api import exam as exam_api
from app.api import sentences as sentences_api
from app.api import conversation as conversation_api
from app.api import gamification as gamification_api
from app.api import pronunciation as pronunciation_api
import app.models  # ensure all models are imported before create_all
from app.migrations.add_exam_prep import run_migration
from app.migrations.add_sentence_srs import run_migration as run_sentence_migration

run_migration()
run_sentence_migration()
Base.metadata.create_all(bind=engine)

os.makedirs("./audio_cache", exist_ok=True)

app = FastAPI(title="Lang Learn API", version="1.0.0")


async def _custom_rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Custom 429 handler that includes retry_after in response body."""
    retry_after = 60  # default fallback seconds
    # Try to parse from slowapi detail string e.g. "20 per 1 minute"
    retry_after_header = request.headers.get("Retry-After")
    if retry_after_header:
        try:
            retry_after = int(retry_after_header)
        except ValueError:
            pass
    return JSONResponse(
        status_code=429,
        content={
            "code": 429,
            "message": "請求過於頻繁，請稍後再試",
            "detail": str(exc.detail),
            "retry_after": retry_after,
        },
        headers={"Retry-After": str(retry_after)},
    )


# Register rate limit exception handler
app.state.limiter = conversation_api.limiter
app.add_exception_handler(RateLimitExceeded, _custom_rate_limit_handler)

app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/audio", StaticFiles(directory="./audio_cache"), name="audio")

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(vocab.router, prefix="/api/v1/vocab", tags=["vocab"])
app.include_router(lessons.router, prefix="/api/v1", tags=["lessons"])
app.include_router(practice.router, prefix="/api/v1/practice", tags=["practice"])
app.include_router(progress.router, prefix="/api/v1/progress", tags=["progress"])
app.include_router(exam_api.router, prefix="/api/v1", tags=["exam"])
app.include_router(sentences_api.router, prefix="/api/v1", tags=["sentences"])
app.include_router(conversation_api.router, prefix="/api/v1", tags=["conversation"])
app.include_router(gamification_api.router, prefix="/api/v1", tags=["gamification"])
app.include_router(pronunciation_api.router, prefix="/api/v1/pronunciation", tags=["pronunciation"])

@app.get("/api/health")
def health():
    import os
    ai_available = bool(os.getenv("OPENAI_API_KEY"))
    return {"code": 0, "data": {"status": "ok", "ai_available": ai_available}, "message": "ok"}
