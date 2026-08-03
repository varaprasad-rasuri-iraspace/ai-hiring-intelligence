"""Unit tests for candidate ranking lookup error handling."""

import os

import pytest
from fastapi import HTTPException

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import rankings as rankings_api  # noqa: E402


class ExplodingEvaluationService:
    def __init__(self, db):
        self.db = db

    async def get_ranking_by_candidate(self, *_args, **_kwargs):
        raise RuntimeError("password=ranking-read-failure")


@pytest.mark.asyncio
async def test_get_candidate_ranking_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(rankings_api, "EvaluationService", ExplodingEvaluationService)

    with pytest.raises(HTTPException) as exc_info:
        await rankings_api.get_candidate_ranking(candidate_id=123, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to fetch ranking. Please try again."
    assert "ranking-read-failure" not in exc_info.value.detail
