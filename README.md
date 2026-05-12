# AI Language Learning Platform — Backend

A production-ready language learning backend built with **FastAPI**, featuring AI-powered pronunciation assessment (OpenAI Whisper), spaced repetition scheduling (SM-2 algorithm), and LLM-based conversational practice.

> Built as part of a full-stack language learning application targeting English, Japanese, and Korean learners.

---

## ✨ Key AI Features

| Feature | Technology | Description |
|---------|-----------|-------------|
| 🎙️ Pronunciation Scoring | OpenAI Whisper (base) | Transcribes user audio and scores pronunciation accuracy against target text |
| 🧠 Spaced Repetition (SRS) | SM-2 Algorithm | Adaptive flashcard scheduling — words resurface based on recall performance |
| 🔊 Text-to-Speech | Microsoft Edge TTS | Native-speaker audio synthesis for EN/JP/KR |
| 🎮 Gamification | XP / Levels / Achievements | Engagement system with streaks, daily check-ins, and milestone rewards |

---

## 🏗️ Architecture

```
lang-learn-backend/
├── app/
│   ├── api/v1/
│   │   ├── auth/          # JWT authentication (bcrypt + jose)
│   │   ├── vocab/         # Vocabulary CRUD + SRS review queue
│   │   ├── courses/       # Course & lesson management
│   │   ├── practice/      # TTS synthesis + Whisper pronunciation scoring
│   │   ├── progress/      # Dashboard, calendar, streak tracking
│   │   ├── gamification/  # XP, levels, achievements, daily check-in
│   │   ├── sentences/     # Sentence-level SRS practice
│   │   └── conversation/  # LLM-powered dialogue practice
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic request/response schemas
│   ├── services/          # Business logic layer
│   └── core/              # Config, DB, security utils
├── tests/                 # 114 pytest tests (unit + integration)
├── scripts/               # Seed data & migration scripts
└── run.py                 # Dev server entry point
```

---

## 🛠️ Tech Stack

- **Python 3.11** + [FastAPI](https://fastapi.tiangolo.com/) + [SQLAlchemy](https://sqlalchemy.org/) (SQLite)
- **[OpenAI Whisper](https://github.com/openai/whisper)** — ASR-based pronunciation evaluation
- **[Edge TTS](https://github.com/rany2/edge-tts)** — Speech synthesis (Jenny / Nanami / SunHi)
- **SM-2 Algorithm** — Leitner-style spaced repetition scheduling
- **JWT** — Stateless authentication (python-jose + bcrypt)
- **pytest** — 114 test cases covering all core endpoints

---

## 📡 API Overview

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | User registration |
| POST | `/api/v1/auth/login` | Login → JWT token |

### Vocabulary & SRS
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/vocab/words` | Word list (filter by language/level) |
| GET | `/api/v1/vocab/review` | SRS review queue |
| POST | `/api/v1/vocab/review` | Submit review result (updates SM-2 schedule) |
| POST | `/api/v1/vocab/srs-add` | Batch add words to SRS |

### AI Practice
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/practice/tts` | Text → speech (MP3) |
| POST | `/api/v1/practice/score` | Audio → Whisper → pronunciation score |

### Progress & Gamification
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/progress/dashboard` | Learning progress overview |
| GET | `/api/v1/progress/streak` | Current streak count |
| GET | `/api/v1/progress/calendar` | Monthly learning calendar |
| GET | `/api/v1/progress/today` | Today's words studied + XP earned |
| GET | `/api/v1/gamification/profile` | XP / level / achievements |
| POST | `/api/v1/gamification/daily-checkin` | Daily check-in |

Full API docs available at `/docs` (Swagger UI) when the server is running.

---

## 🚀 Quick Start

```bash
git clone https://github.com/irislin2502/lang-learn.git
cd lang-learn/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env: set SECRET_KEY, OPENAI_API_KEY (optional for LLM features)

# Run development server
python run.py
# → http://localhost:8200
# → API docs: http://localhost:8200/docs
```

---

## 🧪 Tests

```bash
pytest tests/ -v
# 114 tests — auth, vocab CRUD, SRS logic, TTS, pronunciation scoring, gamification
```

---

## 🔗 Related

- **Frontend**: [lang-learn-frontend](../lang-learn-frontend) — Vue 3 + Vite SPA
- **Flutter App**: Coming soon — cross-platform mobile version
