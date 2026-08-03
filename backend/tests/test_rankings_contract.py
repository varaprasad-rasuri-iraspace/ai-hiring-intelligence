"""Unit tests for rankings API response contract."""

import os
from types import SimpleNamespace

import pytest

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import rankings as rankings_api  # noqa: E402
from app.schemas.task import TaskEnqueueResponse  # noqa: E402


class FakeJobService:
    def __init__(self, db):
        self.db = db

    async def get_job(self, job_id):
        return SimpleNamespace(id=job_id, title="Backend Engineer")


class FakeCandidateService:
    def __init__(self, db):
        self.db = db

    async def get_candidates_by_job(self, _job_id):
        return [SimpleNamespace(id=101), SimpleNamespace(id=102)]


class FakeEvaluationService:
    def __init__(self, db):
        self.db = db

    async def get_evaluation_by_candidate(self, candidate_id):
        score_map = {
            101: 8.7,
            102: 7.9,
        }
        return SimpleNamespace(
            id=1000 + candidate_id,
            candidate_id=candidate_id,
            is_complete=True,
            final_score=score_map[candidate_id],
        )

    async def get_ranking_by_candidate(self, _candidate_id):
        return None

    async def create_ranking(self, evaluation_id, job_id, candidate_id, rank, score, percentile):
        return SimpleNamespace(
            id=2000 + candidate_id,
            evaluation_id=evaluation_id,
            job_id=job_id,
            candidate_id=candidate_id,
            rank=rank,
            score=score,
            percentile=percentile,
        )


class FakeScoringEngine:
    def calculate_percentile(self, score, all_scores):
        ordered = sorted(all_scores, reverse=True)
        return 100.0 if score == ordered[0] else 50.0


class FakeTaskService:
    def __init__(self, db):
        self.db = db

    async def create_task(self, task_type, payload=None):
        return SimpleNamespace(id=1, task_type=task_type, payload=payload or {})


class FakeQueueService:
    async def lpush(self, _key, _value):
        return None


class FakeQueueService:
    async def lpush(self, _key, _value):
        return None


@pytest.mark.asyncio
async def test_rank_job_candidates_returns_expected_contract(monkeypatch):
    monkeypatch.setattr(rankings_api, "JobService", FakeJobService)
    monkeypatch.setattr(rankings_api, "CandidateService", FakeCandidateService)
    monkeypatch.setattr(rankings_api, "EvaluationService", FakeEvaluationService)
    monkeypatch.setattr(rankings_api, "ScoringEngine", FakeScoringEngine)
    monkeypatch.setattr(rankings_api, "TaskService", FakeTaskService)
    monkeypatch.setattr(rankings_api, "QueueService", lambda: FakeQueueService())

    response = await rankings_api.rank_job_candidates(job_id=77, db=object())

    assert isinstance(response, TaskEnqueueResponse)
    assert response.status == "pending"
    assert response.message == "Ranking task queued."
    assert response.task_id == 1
