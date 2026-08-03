"""Unit tests for rankings API error handling."""

import os

import pytest
from fastapi import HTTPException

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import rankings as rankings_api  # noqa: E402


class ExplodingJobService:
    def __init__(self, db):
        self.db = db

    async def get_job(self, _job_id):
        raise RuntimeError("secret_ranking_source=db-password-123")


class FakeJobServiceOk:
    def __init__(self, db):
        self.db = db

    async def get_job(self, job_id):
        return type("Job", (), {"id": job_id, "title": "Demo Role"})()


class ExplodingTaskService:
    def __init__(self):
        pass

    async def create_task(self, *_args, **_kwargs):
        raise RuntimeError("queue-create-failure")


@pytest.mark.asyncio
async def test_get_job_rankings_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(rankings_api, "JobService", ExplodingJobService)

    with pytest.raises(HTTPException) as exc_info:
        await rankings_api.get_job_rankings(job_id=99, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to fetch rankings. Please try again."
    assert "db-password-123" not in exc_info.value.detail


@pytest.mark.asyncio
async def test_rank_job_candidates_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(rankings_api, "JobService", FakeJobServiceOk)
    monkeypatch.setattr(rankings_api, "TaskService", ExplodingTaskService)

    with pytest.raises(HTTPException) as exc_info:
        await rankings_api.rank_job_candidates(job_id=99, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to queue ranking task. Please try again."
    assert "queue-create-failure" not in exc_info.value.detail
