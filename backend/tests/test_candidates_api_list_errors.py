"""Unit tests for candidate list/get/delete API error handling."""

import os

import pytest
from fastapi import HTTPException

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import candidates as candidates_api  # noqa: E402


class ExplodingCandidateService:
    def __init__(self, db):
        self.db = db

    async def get_all_candidates(self, *_args, **_kwargs):
        raise RuntimeError("secret=candidates-list-failure")


@pytest.mark.asyncio
async def test_list_all_candidates_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(candidates_api, "CandidateService", ExplodingCandidateService)

    with pytest.raises(HTTPException) as exc_info:
        await candidates_api.list_all_candidates(db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to list candidates"
    assert "candidates-list-failure" not in exc_info.value.detail
