from __future__ import annotations

import logging
from celery.exceptions import MaxRetriesExceededError
from app.services.dubbing_pipeline import DubbingPipeline
from app.services.s3_service import S3Service
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def process_video_task(
    self,
    input_s3_key: str,
    output_prefix: str,
    target_language: str,
    language_code: str,
    voice_name: str,
    speaking_rate: float,
    pitch: float,
) -> dict[str, str]:
    pipeline = DubbingPipeline()
    s3 = S3Service()

    def progress(percent: int, step: str) -> None:
        self.update_state(state="PROGRESS", meta={"progress": percent, "current_step": step})
        logger.info("Job %s | %s%% | %s", self.request.id, percent, step)

    try:
        result = pipeline.process(
            input_s3_key=input_s3_key,
            output_prefix=output_prefix,
            target_language=target_language,
            language_code=language_code,
            voice_name=voice_name,
            speaking_rate=speaking_rate,
            pitch=pitch,
            progress=progress,
        )
        return {
            "output_key": result["output_key"],
            "srt_key": result["srt_key"],
            "output_url": s3.generate_presigned_url(result["output_key"]),
            "srt_url": s3.generate_presigned_url(result["srt_key"]),
        }
    except MaxRetriesExceededError:
        logger.exception("Job %s failed after max retries", self.request.id)
        raise
