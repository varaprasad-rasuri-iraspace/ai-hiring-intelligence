"""Unit tests for candidates API error handling."""

import os

import pytest
from fastapi import HTTPException

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import candidates as candidates_api  # noqa: E402


class FakeCandidateService:
    def __init__(self, db):
        self.db = db

    async def get_candidate(self, candidate_id):
        return type(
            "Candidate",
            (),
            {
                "id": candidate_id,
                "job_id": 7,
                "is_parsed": True,
                "skills": "[]",
                "experience_details": "[]",
                "education": "[]",
                "certifications": "[]",
                "years_experience": 3,
                "name": "Test Candidate",
            },
        )()


class FakeJobService:
    def __init__(self, db):
        self.db = db

    async def get_job(self, job_id):
        return type(
            "Job",
            (),
            {
                "id": job_id,
                "title": "Backend Engineer",
                "is_analyzed": True,
                "required_skills": "[]",
                "optional_skills": "[]",
                "experience_level": "mid",
                "seniority": "mid",
                "role": "Engineer",
            },
        )()


class ExplodingTaskService:
    def __init__(self, db):
        self.db = db

    async def create_task(self, task_type, payload=None):
        raise RuntimeError("do-not-leak-task-create")


class ExplodingEvaluationService:
    def __init__(self, db):
        self.db = db

    async def create_evaluation(self, _candidate_id):
        raise RuntimeError("sensitive_eval_error=do-not-leak")


class FakeScoringEngine:
    def calculate(self, **_kwargs):
        return 5.0, {"total": 5.0}


class FakeSkillsAgent:
    async def match(self, **_kwargs):
        return type(
            "Skills",
            (),
            {
                "matched_skills": [],
                "missing_skills": [],
                "match_percentage": 0.0,
                "match_quality": "poor",
            },
        )()


class FakeTransferableAgent:
    async def analyze(self, **_kwargs):
        return type(
            "Transferable",
            (),
            {"skills": [], "total_transferable": 0, "overall_transferability_score": 0.0},
        )()


class FakeExperienceAgent:
    async def evaluate(self, **_kwargs):
        return type(
            "Experience",
            (),
            {"experience_score": 0.0, "overall_assessment": "ok", "strengths": [], "concerns": []},
        )()


class FakeRiskAgent:
    async def analyze(self, **_kwargs):
        return type(
            "Risk",
            (),
            {
                "risks": [],
                "risk_score": 50.0,
                "overall_assessment": "ok",
                "hiring_recommendation": "review",
            },
        )()

    def get_high_severity_risks(self, _risk):
        return []


class FakeJustificationAgent:
    async def generate(self, **_kwargs):
        return type(
            "Justification",
            (),
            {
                "strengths": [],
                "weaknesses": [],
                "reasoning": "ok",
                "summary": "ok",
                "recommendation": "review",
            },
        )()


class FakeInterviewAgent:
    async def generate(self, **_kwargs):
        return type(
            "Interview",
            (),
            {"focus_areas": [], "overall_guidance": "ok", "estimated_interview_rounds": 2},
        )()


@pytest.mark.asyncio
async def test_evaluate_candidate_internal_error_returns_safe_message(monkeypatch):
    monkeypatch.setattr(candidates_api, "CandidateService", FakeCandidateService)
    monkeypatch.setattr(candidates_api, "JobService", FakeJobService)
    monkeypatch.setattr(candidates_api, "EvaluationService", ExplodingEvaluationService)
    monkeypatch.setattr(candidates_api, "ScoringEngine", FakeScoringEngine)
    monkeypatch.setattr(candidates_api, "SkillsMatchAgent", FakeSkillsAgent)
    monkeypatch.setattr(candidates_api, "TransferableSkillsAgent", FakeTransferableAgent)
    monkeypatch.setattr(candidates_api, "ExperienceEvaluationAgent", FakeExperienceAgent)
    monkeypatch.setattr(candidates_api, "RiskAnalysisAgent", FakeRiskAgent)
    monkeypatch.setattr(candidates_api, "JustificationAgent", FakeJustificationAgent)
    monkeypatch.setattr(candidates_api, "InterviewGuidanceAgent", FakeInterviewAgent)
    monkeypatch.setattr(candidates_api, "TaskService", ExplodingTaskService)

    with pytest.raises(HTTPException) as exc_info:
        await candidates_api.evaluate_candidate(candidate_id=42, db=object())

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to queue evaluation task. Please try again."
    assert "do-not-leak" not in exc_info.value.detail
