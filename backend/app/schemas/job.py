from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    job_id: str
    filename: str
    s3_key: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int = Field(ge=0, le=100)
    current_step: str | None = None
    error: str | None = None


class JobResultResponse(BaseModel):
    job_id: str
    status: str
    output_url: str | None = None
    srt_url: str | None = None
