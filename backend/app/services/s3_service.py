from __future__ import annotations

import logging
import os
from pathlib import Path
import boto3
from botocore.client import Config
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class S3Service:
    def __init__(self) -> None:
        settings = get_settings()
        self.bucket_name = settings.aws_s3_bucket
        if not self.bucket_name:
            raise ValueError(
                "AWS_S3_BUCKET is empty. Check backend/.env and AWS_S3_BUCKET env var."
            )
        self.client = boto3.client(
            "s3",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id or None,
            aws_secret_access_key=settings.aws_secret_access_key or None,
            config=Config(signature_version="s3v4"),
        )

    def upload_file(self, file_path: str | Path, key: str) -> str:
        logger.info("Uploading to S3: %s", key)
        self.client.upload_file(str(file_path), self.bucket_name, key)
        return key

    def upload_bytes(self, data: bytes, key: str, content_type: str) -> str:
        self.client.put_object(Bucket=self.bucket_name, Key=key, Body=data, ContentType=content_type)
        return key

    def download_file(self, key: str, destination: str | Path) -> str:
        os.makedirs(Path(destination).parent, exist_ok=True)
        self.client.download_file(self.bucket_name, key, str(destination))
        return str(destination)

    def generate_presigned_url(self, key: str, expires_seconds: int = 86400) -> str:
        return self.client.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self.bucket_name, "Key": key},
            ExpiresIn=expires_seconds,
        )
