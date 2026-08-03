"""Unit tests for jobs API error handling."""

from datetime import datetime, timezone
import os
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import jobs as jobs_api  # noqa: E402
from app.schemas.job import JobCreate  # noqa: E402


class ExplodingJobService:
    """Fake service that raises on create to simulate internal failure."""

    def __init__(self, db):
        self.db = db

    async def create_job(self, *_args, **_kwargs):
        raise RuntimeError("db_password=supersecret123")


class FakeJobServiceOk:
    """Fake job service that creates a minimal job object."""

    def __init__(self, db):
        self.db = db

    async def create_job(self, job_data):
        return SimpleNamespace(
            id=123,
            title=job_data.title,
            description=job_data.description,
            role=None,
            required_skills="[]",
            optional_skills="[]",
            experience_level=None,
            seniority=None,
            domain=None,
            is_analyzed=False,
            created_at=datetime.now(timezone.utc),
        )

    async def update_job_analysis(self, job_id, analysis):
        return SimpleNamespace(
            id=job_id,
            title="Backend Engineer",
            description="Build APIs and services.",
            role=analysis.role,
            required_skills=analysis.required_skills,
            optional_skills=analysis.optional_skills,
            experience_level=analysis.experience_level,
            seniority=analysis.seniority,
            domain=analysis.domain,
            is_analyzed=True,
            created_at=datetime.now(timezone.utc),
        )


class ExplodingJDAgent:
    """Fake agent that simulates an AI failure."""

    def analyze(self, *_args, **_kwargs):
        raise RuntimeError("llm_timeout=hidden-value")


@pytest.mark.asyncio
async def test_analyze_job_create_failure_returns_safe_message(monkeypatch):
    monkeypatch.setattr(jobs_api, "JobService", ExplodingJobService)

    payload = JobCreate(title="Backend Engineer", description="Build APIs and services.")

    with pytest.raises(HTTPException) as exc_info:
        await jobs_api.analyze_job(job_data=payload, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to create job"
    assert "supersecret123" not in exc_info.value.detail


@pytest.mark.asyncio
async def test_analyze_job_ai_failure_returns_empty_analysis(monkeypatch):
    monkeypatch.setattr(jobs_api, "JobService", FakeJobServiceOk)
    monkeypatch.setattr(jobs_api, "JDUnderstandingAgent", lambda: ExplodingJDAgent())

    payload = JobCreate(title="Backend Engineer", description="Build APIs and services.")

    response = await jobs_api.analyze_job(job_data=payload, db=object())

    assert response.job.id == 123
    assert response.job.is_analyzed is True
    assert response.analysis is not None
    assert response.analysis.required_skills == []
    assert response.analysis.optional_skills == []
