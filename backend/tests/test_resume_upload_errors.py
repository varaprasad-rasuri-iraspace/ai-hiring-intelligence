"""Unit tests for resume upload error handling."""

import io
import os

import pytest
from fastapi import HTTPException
from starlette.datastructures import UploadFile

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import resumes as resumes_api  # noqa: E402


class ExplodingCandidateService:
    """Fake service that raises an internal error during upload flow."""

    def __init__(self, db):
        self.db = db

    async def create_candidate(self, *_args, **_kwargs):
        raise RuntimeError("sensitive_password=supersecret123")


class FakeResumeStorageService:
    """Fake storage service that tracks cleanup calls."""

    def __init__(self):
        self.deleted = []

    async def store_resume(self, content, object_key, content_type=None):
        return f"storage://{object_key}"

    async def materialize_resume(self, storage_ref):
        return storage_ref, False

    async def delete(self, storage_ref):
        self.deleted.append(storage_ref)


@pytest.mark.asyncio
async def test_upload_resume_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf"])
    monkeypatch.setattr(resumes_api, "CandidateService", ExplodingCandidateService)
    monkeypatch.setattr(resumes_api, "ResumeStorageService", FakeResumeStorageService)
    monkeypatch.setattr(resumes_api.uuid, "uuid4", lambda: "test-upload-id")

    upload_file = UploadFile(filename="candidate.pdf", file=io.BytesIO(b"resume content"))

    with pytest.raises(HTTPException) as exc_info:
        await resumes_api.upload_resume(job_id=1, file=upload_file, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to process resume. Please try again."
    assert "supersecret123" not in exc_info.value.detail


@pytest.mark.asyncio
async def test_upload_resume_rejects_unsupported_extension(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf", ".docx"])

    upload_file = UploadFile(filename="candidate.exe", file=io.BytesIO(b"binary"))

    with pytest.raises(HTTPException) as exc_info:
        await resumes_api.upload_resume(job_id=1, file=upload_file, db=object())

    assert exc_info.value.status_code == 400
    assert "Unsupported file type." in exc_info.value.detail
    assert ".pdf" in exc_info.value.detail
    assert ".docx" in exc_info.value.detail


@pytest.mark.asyncio
async def test_upload_resume_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf"])
    monkeypatch.setattr(
        resumes_api,
        "settings",
        type(
            "SettingsOverride",
            (),
            {
                "max_file_size_mb": 1,
                "max_file_size_bytes": 1024 * 1024,
                "upload_dir": resumes_api.settings.upload_dir,
            },
        )(),
    )

    upload_file = UploadFile(
        filename="candidate.pdf",
        file=io.BytesIO(b"1234567890" * (1024 * 1024 // 10 + 1)),
    )

    with pytest.raises(HTTPException) as exc_info:
        await resumes_api.upload_resume(job_id=1, file=upload_file, db=object())

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "File too large. Max size: 1MB"


@pytest.mark.asyncio
async def test_upload_resume_rejects_empty_filename_without_extension(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf", ".docx"])

    # Edge case: empty filename means no extension, should be rejected by type check.
    upload_file = UploadFile(filename="", file=io.BytesIO(b"resume content"))

    with pytest.raises(HTTPException) as exc_info:
        await resumes_api.upload_resume(job_id=1, file=upload_file, db=object())

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Filename is required."


@pytest.mark.asyncio
async def test_upload_resume_rejects_none_filename(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf", ".docx"])

    upload_file = UploadFile(filename=None, file=io.BytesIO(b"resume content"))

    with pytest.raises(HTTPException) as exc_info:
        await resumes_api.upload_resume(job_id=1, file=upload_file, db=object())

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Filename is required."
