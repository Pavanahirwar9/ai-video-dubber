from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
import requests
from app.core.config import BACKEND_ROOT, get_settings


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str


class AIService:
    def __init__(self) -> None:
        self.settings = get_settings()
        # Import the google client after setting credentials env var so ADC picks it up.
        self.texttospeech = None

        # Some local installs (e.g. PostgreSQL) can set broken TLS env vars that
        # break Google Cloud clients. Force a known-good CA bundle.
        for k in [
            "REQUESTS_CA_BUNDLE",
            "SSL_CERT_FILE",
            "SSL_CERT_DIR",
            "CURL_CA_BUNDLE",
            "CA_BUNDLE",
        ]:
            os.environ.pop(k, None)
        try:
            import certifi

            ca_path = certifi.where()
            os.environ["SSL_CERT_FILE"] = ca_path
            os.environ["REQUESTS_CA_BUNDLE"] = ca_path
            os.environ["CURL_CA_BUNDLE"] = ca_path
            os.environ["GRPC_DEFAULT_SSL_ROOTS_FILE_PATH"] = ca_path
        except Exception:
            pass

        if self.settings.google_tts_credentials_json:
            # Allow both Docker-style `/app/credentials/...` paths and local
            # `backend/credentials/...` paths for manual runs.
            raw_str = self.settings.google_tts_credentials_json
            raw_path = Path(raw_str)
            resolved_path = raw_path

            # Normalize slashes so both `/app/credentials/x.json` and `\app\credentials\x.json` match.
            normalized = raw_str.replace("\\", "/")
            if normalized.startswith("/app/credentials/"):
                resolved_path = BACKEND_ROOT / "credentials" / raw_path.name
            elif not raw_path.is_absolute():
                resolved_path = BACKEND_ROOT / raw_path

            if not resolved_path.exists():
                raise FileNotFoundError(f"Google TTS credentials JSON not found: {resolved_path}")

            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(resolved_path)
        from google.cloud import texttospeech as _texttospeech  # noqa: WPS433

        self.texttospeech = _texttospeech
        self.tts_client = _texttospeech.TextToSpeechClient()

    def transcribe_audio(self, audio_path: str) -> list[TranscriptSegment]:
        with open(audio_path, "rb") as file:
            response = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                files={"file": (Path(audio_path).name, file, "audio/wav")},
                data={"model": self.settings.groq_whisper_model, "response_format": "verbose_json"},
                timeout=180,
            )
        response.raise_for_status()
        payload = response.json()
        segments = payload.get("segments", [])
        return [
            TranscriptSegment(start=float(seg["start"]), end=float(seg["end"]), text=seg["text"].strip())
            for seg in segments
            if seg.get("text")
        ]

    def translate_text(self, text: str, target_language: str, source_language: str = "auto") -> str:
        payload = {"q": text, "target": target_language}
        if source_language != "auto":
            payload["source"] = source_language
        response = requests.post(
            "https://translation.googleapis.com/language/translate/v2",
            params={"key": self.settings.google_translate_api_key},
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["data"]["translations"][0]["translatedText"]

    def synthesize_speech(
        self,
        text: str,
        language_code: str,
        voice_name: str,
        speaking_rate: float = 1.0,
        pitch: float = 0.0,
    ) -> bytes:
        texttospeech = self.texttospeech
        ssml_text = f"<speak>{text}<break time='250ms'/></speak>"
        synthesis_input = texttospeech.SynthesisInput(ssml=ssml_text)
        voice = texttospeech.VoiceSelectionParams(language_code=language_code, name=voice_name)
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=speaking_rate,
            pitch=pitch,
        )
        response = self.tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config,
        )
        return response.audio_content

    @staticmethod
    def to_srt(segments: list[TranscriptSegment]) -> str:
        def fmt(seconds: float) -> str:
            ms = int((seconds % 1) * 1000)
            total = int(seconds)
            h = total // 3600
            m = (total % 3600) // 60
            s = total % 60
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

        lines: list[str] = []
        for idx, segment in enumerate(segments, start=1):
            lines.extend([str(idx), f"{fmt(segment.start)} --> {fmt(segment.end)}", segment.text, ""])
        return "\n".join(lines)
