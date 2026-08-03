"""Resume storage abstraction with object-storage and local fallback support."""

from __future__ import annotations

import asyncio
import logging
import os
import tempfile
from pathlib import Path

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class StorageError(Exception):
    """Raised when resume storage operations fail."""


class ResumeStorageService:
    """Store and retrieve resume files from S3-compatible storage."""

    def __init__(self):
        self.local_root = Path(settings.upload_dir)
        self.local_root.mkdir(parents=True, exist_ok=True)

        self.bucket = (settings.resume_storage_bucket or "").strip()
        self.endpoint_url = (settings.resume_storage_endpoint_url or "").strip()
        self.access_key_id = (settings.resume_storage_access_key_id or "").strip()
        self.secret_access_key = (settings.resume_storage_secret_access_key or "").strip()
        self.region = (settings.resume_storage_region or "").strip() or "us-east-1"
        self.force_path_style = settings.resume_storage_force_path_style
        self.configured = bool(
            self.bucket
            and self.endpoint_url
            and self.access_key_id
            and self.secret_access_key
        )

        self._client = None
        if self.configured:
            self._client = boto3.client(
                "s3",
                endpoint_url=self.endpoint_url,
                aws_access_key_id=self.access_key_id,
                aws_secret_access_key=self.secret_access_key,
                region_name=self.region,
                config=BotoConfig(
                    signature_version="s3v4",
                    s3={"addressing_style": "path" if self.force_path_style else "virtual"},
                ),
            )

    def is_configured(self) -> bool:
        return self.configured

    @property
    def storage_backend(self) -> str:
        """
        Name of the storage backend this service is configured to use.

        - "supabase" when the S3 endpoint points at Supabase Storage
          (recognised by the `/storage/v1/s3` path).
        - "s3" for any other S3-compatible bucket.
        - "local" when no S3 credentials are configured (disk fallback).
        """
        if not self.configured:
            return "local"
        if "supabase.co/storage/v1/s3" in self.endpoint_url.lower():
            return "supabase"
        return "s3"

    async def store_resume(self, content: bytes, object_key: str, content_type: str | None = None) -> str:
        """Store resume bytes and return the storage reference."""
        if self.configured:
            await asyncio.to_thread(
                self._client.put_object,
                Bucket=self.bucket,
                Key=object_key,
                Body=content,
                ContentType=content_type or "application/octet-stream",
            )
            return object_key

        local_path = self.local_root / object_key
        local_path.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(local_path.write_bytes, content)
        return str(local_path)

    async def materialize_resume(self, storage_ref: str) -> tuple[str, bool]:
        """Make a resume available on local disk for parser consumption."""
        if not self.configured:
            return storage_ref, False

        suffix = Path(storage_ref).suffix
        fd, tmp_path = tempfile.mkstemp(prefix="resume-", suffix=suffix)
        os.close(fd)

        try:
            def _download() -> None:
                with open(tmp_path, "wb") as local_file:
                    self._client.download_fileobj(self.bucket, storage_ref, local_file)

            await asyncio.to_thread(_download)
            return tmp_path, True
        except (ClientError, BotoCoreError) as exc:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            logger.warning("Resume download failed for %s: %s", storage_ref, type(exc).__name__)
            raise StorageError("Resume file not found.") from exc

    async def delete(self, storage_ref: str) -> None:
        """Delete a stored resume reference."""
        if self.configured:
            try:
                await asyncio.to_thread(self._client.delete_object, Bucket=self.bucket, Key=storage_ref)
            except (ClientError, BotoCoreError):
                logger.warning("Failed to delete storage object: %s", storage_ref)
            return

        if storage_ref and os.path.exists(storage_ref):
            try:
                os.remove(storage_ref)
            except OSError:
                logger.warning("Failed to delete local resume file: %s", storage_ref)
