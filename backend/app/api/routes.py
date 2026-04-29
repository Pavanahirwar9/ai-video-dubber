from __future__ import annotations

from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from celery.result import AsyncResult
from app.core.config import get_settings
from app.schemas.job import JobResultResponse, JobStatusResponse, UploadResponse
from app.services.s3_service import S3Service
from app.workers.celery_app import celery_app
from app.workers.tasks import process_video_task

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    target_language: str = Form(...),
    language_code: str = Form(...),
    voice_name: str | None = Form(default=None),
    speaking_rate: float = Form(default=1.0),
    pitch: float = Form(default=0.0),
) -> UploadResponse:
    settings = get_settings()
    s3 = S3Service()
    voice_name = voice_name or settings.google_tts_default_voice

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is missing.")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".mp4", ".mov", ".mkv", ".webm"}:
        raise HTTPException(status_code=400, detail="Unsupported file format.")

    job_id = uuid4().hex
    input_key = f"uploads/{job_id}/{file.filename}"
    output_prefix = f"outputs/{job_id}"
    raw = await file.read()

    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large.")

    s3.upload_bytes(raw, input_key, file.content_type or "video/mp4")
    process_video_task.apply_async(
        kwargs={
            "input_s3_key": input_key,
            "output_prefix": output_prefix,
            "target_language": target_language,
            "language_code": language_code,
            "voice_name": voice_name,
            "speaking_rate": speaking_rate,
            "pitch": pitch,
        },
        task_id=job_id,
    )

    return UploadResponse(job_id=job_id, filename=file.filename, s3_key=input_key)


@router.get("/status/{job_id}", response_model=JobStatusResponse)
def job_status(job_id: str) -> JobStatusResponse:
    task = AsyncResult(job_id, app=celery_app)
    if task.state == "PENDING":
        return JobStatusResponse(job_id=job_id, status="queued", progress=0, current_step="Waiting in queue")
    if task.state == "PROGRESS":
        meta = task.info or {}
        return JobStatusResponse(
            job_id=job_id,
            status="processing",
            progress=int(meta.get("progress", 0)),
            current_step=meta.get("current_step"),
        )
    if task.state == "SUCCESS":
        return JobStatusResponse(job_id=job_id, status="completed", progress=100, current_step="Completed")
    if task.state == "FAILURE":
        return JobStatusResponse(job_id=job_id, status="failed", progress=100, error=str(task.info))
    return JobStatusResponse(job_id=job_id, status=task.state.lower(), progress=0)


@router.get("/result/{job_id}", response_model=JobResultResponse)
def job_result(job_id: str) -> JobResultResponse:
    task = AsyncResult(job_id, app=celery_app)
    if task.state != "SUCCESS":
        return JobResultResponse(job_id=job_id, status=task.state.lower())
    result = task.result or {}
    return JobResultResponse(
        job_id=job_id,
        status="completed",
        output_url=result.get("output_url"),
        srt_url=result.get("srt_url"),
    )
