from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path
from typing import Callable
from uuid import uuid4
from app.core.config import get_settings
from app.services.ai_services import AIService, TranscriptSegment
from app.services.s3_service import S3Service

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], None]


class DubbingPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.s3 = S3Service()
        self.ai = AIService()

    def _run_ffmpeg(self, args: list[str]) -> None:
        cmd = ["ffmpeg", "-y", *args]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {result.stderr}")

    def _extract_audio(self, video_path: str, audio_path: str) -> None:
        self._run_ffmpeg(["-i", video_path, "-vn", "-ac", "1", "-ar", "16000", audio_path])

    def _concat_audio_files(self, audio_files: list[str], output_path: str) -> None:
        list_file = Path(output_path).with_suffix(".txt")
        list_file.write_text("\n".join([f"file '{Path(p).resolve().as_posix()}'" for p in audio_files]), encoding="utf-8")
        self._run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", output_path])

    def _replace_audio(self, source_video: str, dubbed_audio: str, output_video: str) -> None:
        self._run_ffmpeg(
            [
                "-i",
                source_video,
                "-i",
                dubbed_audio,
                "-c:v",
                "copy",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-shortest",
                output_video,
            ]
        )

    def process(
        self,
        input_s3_key: str,
        output_prefix: str,
        target_language: str,
        language_code: str,
        voice_name: str,
        speaking_rate: float,
        pitch: float,
        progress: ProgressCallback,
    ) -> dict[str, str]:
        workdir = Path(self.settings.temp_dir) / uuid4().hex
        os.makedirs(workdir, exist_ok=True)
        source_video = workdir / "source.mp4"
        extracted_audio = workdir / "source.wav"
        merged_audio = workdir / "dubbed.mp3"
        output_video = workdir / "output.mp4"

        progress(5, "Downloading source video from S3")
        self.s3.download_file(input_s3_key, source_video)

        progress(15, "Extracting source audio")
        self._extract_audio(str(source_video), str(extracted_audio))

        progress(30, "Transcribing with Whisper")
        segments: list[TranscriptSegment] = self.ai.transcribe_audio(str(extracted_audio))
        if not segments:
            raise RuntimeError("No speech detected in source video.")

        progress(45, "Translating transcript chunks")
        translated_segments: list[TranscriptSegment] = []
        for segment in segments:
            translated = self.ai.translate_text(segment.text, target_language=target_language)
            translated_segments.append(TranscriptSegment(start=segment.start, end=segment.end, text=translated))

        progress(65, "Generating speech chunks with Google TTS")
        chunk_paths: list[str] = []
        for idx, segment in enumerate(translated_segments):
            chunk_path = workdir / f"chunk_{idx}.mp3"
            audio_bytes = self.ai.synthesize_speech(
                text=segment.text,
                language_code=language_code,
                voice_name=voice_name,
                speaking_rate=speaking_rate,
                pitch=pitch,
            )
            chunk_path.write_bytes(audio_bytes)
            chunk_paths.append(str(chunk_path))

        progress(78, "Concatenating generated speech")
        self._concat_audio_files(chunk_paths, str(merged_audio))

        progress(88, "Merging dubbed audio with source video")
        self._replace_audio(str(source_video), str(merged_audio), str(output_video))

        progress(94, "Uploading dubbed assets to S3")
        output_key = f"{output_prefix}/dubbed-output.mp4"
        srt_key = f"{output_prefix}/captions.srt"
        self.s3.upload_file(output_video, output_key)
        self.s3.upload_bytes(self.ai.to_srt(translated_segments).encode("utf-8"), srt_key, "text/plain")

        progress(100, "Completed")
        return {"output_key": output_key, "srt_key": srt_key}
