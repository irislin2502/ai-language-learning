"""
ASR Real Integration Tests — P004 Task (Critic requirement)

These tests use the *real* Whisper model and a real audio file.
They are skipped automatically when:
  - The `whisper` package is not installed
  - OR the audio fixture file is not present

To run them locally:
  1. pip install openai-whisper
  2. Ensure tests/fixtures/hello_en.wav exists (any short WAV with clear speech)
  3. pytest tests/test_asr_integration.py -v
"""

import io
import os
import struct
import wave

import pytest

# ── availability checks ────────────────────────────────────────────────────────

def _whisper_available() -> bool:
    try:
        import whisper  # noqa: F401
        return True
    except ImportError:
        return False


def _ffmpeg_available() -> bool:
    import shutil
    return shutil.which("ffmpeg") is not None


WHISPER_AVAILABLE = _whisper_available()
FFMPEG_AVAILABLE = _ffmpeg_available()
ASR_AVAILABLE = WHISPER_AVAILABLE and FFMPEG_AVAILABLE

skip_if_no_asr = pytest.mark.skipif(
    not ASR_AVAILABLE,
    reason=(
        "Real ASR requires both openai-whisper and ffmpeg. "
        f"whisper={'ok' if WHISPER_AVAILABLE else 'missing'}, "
        f"ffmpeg={'ok' if FFMPEG_AVAILABLE else 'missing'}"
    ),
)

# Keep backward-compat alias
skip_if_no_whisper = skip_if_no_asr

# ── helpers ────────────────────────────────────────────────────────────────────

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
HELLO_EN_WAV = os.path.join(FIXTURES_DIR, "hello_en.wav")


def _create_minimal_wav(path: str, text_hint: str = "hello") -> None:
    """Create a minimal valid WAV file with silence (1 second, 16kHz mono).

    Whisper will transcribe silence as empty or near-empty, but the pipeline
    should still complete without errors and return a dict with the right keys.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sample_rate = 16000
    duration_s = 1
    n_frames = sample_rate * duration_s
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        # Write silence (all zeros)
        wf.writeframes(b"\x00\x00" * n_frames)


# ── fixtures ───────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def silence_wav_path(tmp_path_factory):
    """Generate a 1-second silent WAV file for integration tests."""
    path = str(tmp_path_factory.mktemp("asr") / "silence.wav")
    _create_minimal_wav(path)
    return path


@pytest.fixture(scope="module")
def hello_wav_path():
    """Return path to pre-recorded hello_en.wav if it exists, else skip."""
    if not os.path.exists(HELLO_EN_WAV):
        pytest.skip(f"Pre-recorded audio not found: {HELLO_EN_WAV}")
    return HELLO_EN_WAV


# ── tests ──────────────────────────────────────────────────────────────────────

class TestASRServiceDirect:
    """Test the score_pronunciation service function directly (no HTTP layer)."""

    @skip_if_no_whisper
    def test_score_pronunciation_returns_expected_keys(self, silence_wav_path):
        """
        Happy path: score_pronunciation must return a dict with
        'score', 'feedback', and 'transcribed' — regardless of audio content.
        """
        import asyncio
        from app.services.asr import score_pronunciation

        result = asyncio.get_event_loop().run_until_complete(
            score_pronunciation(silence_wav_path, "hello", "en")
        )

        assert isinstance(result, dict), "score_pronunciation must return a dict"
        assert "score" in result, "result must contain 'score'"
        assert "feedback" in result, "result must contain 'feedback'"
        assert "transcribed" in result, "result must contain 'transcribed'"

    @skip_if_no_whisper
    def test_score_pronunciation_score_is_integer_in_range(self, silence_wav_path):
        """Score must be an integer between 0 and 100 inclusive."""
        import asyncio
        from app.services.asr import score_pronunciation

        result = asyncio.get_event_loop().run_until_complete(
            score_pronunciation(silence_wav_path, "hello world", "en")
        )

        assert isinstance(result["score"], int), "score must be int"
        assert 0 <= result["score"] <= 100, f"score out of range: {result['score']}"

    @skip_if_no_whisper
    def test_score_pronunciation_feedback_is_non_empty_string(self, silence_wav_path):
        """Feedback must be a non-empty string."""
        import asyncio
        from app.services.asr import score_pronunciation

        result = asyncio.get_event_loop().run_until_complete(
            score_pronunciation(silence_wav_path, "test", "en")
        )

        assert isinstance(result["feedback"], str)
        assert len(result["feedback"]) > 0, "feedback must not be empty"

    @skip_if_no_whisper
    def test_score_pronunciation_japanese_no_crash(self, silence_wav_path):
        """Japanese language path should complete without exception."""
        import asyncio
        from app.services.asr import score_pronunciation

        result = asyncio.get_event_loop().run_until_complete(
            score_pronunciation(silence_wav_path, "おはようございます", "ja")
        )

        assert "score" in result
        assert "transcribed" in result


class TestASREndpointIntegration:
    """Test the /api/v1/practice/score endpoint with real Whisper (no mock)."""

    @skip_if_no_whisper
    def test_score_endpoint_real_asr_returns_200(self, client, auth_headers, silence_wav_path):
        """
        End-to-end: upload a real WAV → endpoint calls real Whisper →
        response must be 200 with correct JSON structure.
        """
        with open(silence_wav_path, "rb") as f:
            resp = client.post(
                "/api/v1/practice/score",
                files={"audio": ("test.wav", f, "audio/wav")},
                data={"target_text": "hello world", "language": "en"},
                headers=auth_headers,
            )

        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["code"] == 0
        data = body["data"]
        assert "score" in data
        assert "feedback" in data
        assert "transcribed" in data
        assert isinstance(data["score"], int)
        assert 0 <= data["score"] <= 100

    @skip_if_no_whisper
    def test_score_endpoint_with_prerecorded_hello(self, client, auth_headers, hello_wav_path):
        """
        Happy path with real speech: upload hello_en.wav →
        transcription must be non-empty and score must be > 0.
        """
        with open(hello_wav_path, "rb") as f:
            resp = client.post(
                "/api/v1/practice/score",
                files={"audio": ("hello_en.wav", f, "audio/wav")},
                data={"target_text": "hello", "language": "en"},
                headers=auth_headers,
            )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data["transcribed"]) > 0, "Transcription should not be empty for real speech"
        assert data["score"] > 0, "Score should be > 0 for real speech matching target"


# ── Edge case tests (mock-based, no real Whisper needed) ─────────────────────

class TestASREdgeCases:
    """
    Edge case tests for the ASR service (score_pronunciation).
    These use unittest.mock to patch _run_whisper so no real Whisper install
    is needed. Tests cover: pure noise, super-long audio, non-English downgrade.
    """

    def test_pure_noise_input_returns_valid_structure(self, tmp_path):
        """
        When Whisper receives noise and returns empty transcription,
        score_pronunciation must still return all expected keys with
        score=0 (empty match) and non-empty feedback string.
        """
        import asyncio
        from unittest.mock import patch

        noise_wav = str(tmp_path / "noise.wav")
        # Generate white-noise-like WAV (random bytes packed as int16)
        import random, wave
        os.makedirs(os.path.dirname(noise_wav), exist_ok=True)
        with wave.open(noise_wav, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            frames = bytes([random.randint(0, 255) for _ in range(16000 * 2)])
            wf.writeframes(frames)

        # Whisper transcribing pure noise typically returns empty or garbage text
        with patch("app.services.asr._run_whisper", return_value={"text": ""}):
            from app.services.asr import score_pronunciation
            result = asyncio.get_event_loop().run_until_complete(
                score_pronunciation(noise_wav, "hello", "en")
            )

        assert isinstance(result, dict), "Must return dict"
        assert "score" in result
        assert "feedback" in result
        assert "transcribed" in result
        assert result["score"] == 0, "Empty transcription vs target should yield score 0"
        assert isinstance(result["feedback"], str) and len(result["feedback"]) > 0

    def test_very_long_audio_truncation_does_not_crash(self, tmp_path):
        """
        Simulates Whisper truncating a 30-min audio to partial transcription.
        score_pronunciation must complete without error and return valid output.
        """
        import asyncio
        from unittest.mock import patch

        long_wav = str(tmp_path / "long.wav")
        # Create a minimal WAV (doesn't matter, whisper is mocked)
        with wave.open(long_wav, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"\x00\x00" * 100)

        # Whisper returns only first 30s worth of text (typical truncation)
        partial_transcription = "hello world " * 50  # long partial result
        with patch("app.services.asr._run_whisper", return_value={"text": partial_transcription}):
            from app.services.asr import score_pronunciation
            result = asyncio.get_event_loop().run_until_complete(
                score_pronunciation(long_wav, "hello world", "en")
            )

        assert isinstance(result, dict)
        assert "score" in result
        assert isinstance(result["score"], int)
        assert 0 <= result["score"] <= 100, f"Score out of range: {result['score']}"
        assert "feedback" in result and len(result["feedback"]) > 0

    def test_non_english_segment_in_english_task_gracefully_handled(self, tmp_path):
        """
        When user speaks Korean/Chinese in an English practice task,
        Whisper may return non-English transcription.
        score_pronunciation must handle this gracefully — low score, valid output.
        """
        import asyncio
        from unittest.mock import patch

        mixed_wav = str(tmp_path / "mixed_lang.wav")
        with wave.open(mixed_wav, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"\x00\x00" * 100)

        # Simulate Whisper returning Korean text for an English task
        korean_transcription = "안녕하세요 여러분"
        with patch("app.services.asr._run_whisper", return_value={"text": korean_transcription}):
            from app.services.asr import score_pronunciation
            result = asyncio.get_event_loop().run_until_complete(
                score_pronunciation(mixed_wav, "hello everyone", "en")
            )

        assert isinstance(result, dict)
        assert "score" in result and "feedback" in result and "transcribed" in result
        # Non-English output vs English target → very low similarity score
        assert result["score"] < 50, (
            f"Non-English transcription should yield low score, got {result['score']}"
        )
        assert result["transcribed"] == korean_transcription.strip()
        assert isinstance(result["feedback"], str) and len(result["feedback"]) > 0
