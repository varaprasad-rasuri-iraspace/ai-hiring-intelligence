"""Unit tests for jobs list/get/delete API error handling."""

import os

import pytest
from fastapi import HTTPException

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import jobs as jobs_api  # noqa: E402


class ExplodingJobService:
    def __init__(self, db):
        self.db = db

    async def get_jobs(self, *_args, **_kwargs):
        raise RuntimeError("token=jobs-list-failure")


@pytest.mark.asyncio
async def test_list_jobs_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(jobs_api, "JobService", ExplodingJobService)

    with pytest.raises(HTTPException) as exc_info:
        await jobs_api.list_jobs(db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to list jobs"
    assert "jobs-list-failure" not in exc_info.value.detail
