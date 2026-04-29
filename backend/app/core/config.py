from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    app_name: str = "AI Auto Dubbing Dashboard API"
    app_env: str = "development"
    api_prefix: str = "/api"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    aws_region: str = "us-east-1"
    aws_s3_bucket: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    groq_api_key: str = ""
    groq_whisper_model: str = "whisper-large-v3"
    google_translate_api_key: str = ""
    google_tts_credentials_json: str = ""
    google_tts_default_voice: str = "en-US-Wavenet-D"
    backend_public_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173"
    temp_dir: str = "/tmp/auto-dubber"
    max_upload_mb: int = 1024

    # Use an absolute path so `uvicorn` / `celery` working directory changes
    # do not cause different `.env` files to be loaded.
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


def get_settings() -> Settings:
    return Settings()
