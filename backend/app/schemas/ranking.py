"""Pydantic schemas for Ranking-related operations"""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class RankingResponse(BaseModel):
    """Single ranking response"""
    model_config = ConfigDict(from_attributes=True)

    rank: int
    candidate_id: int
    candidate_name: str | None = None
    score: float
    percentile: float | None = None
    
    # Key evaluation points
    strengths: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    interview_focus: list[str] = Field(default_factory=list)
    
    summary: str | None = None
    created_at: datetime


class RankingListResponse(BaseModel):
    """List of rankings for a job"""
    job_id: int
    job_title: str
    total_candidates: int
    rankings: list[RankingResponse]


class RankingSummaryItem(BaseModel):
    """Ranking item used in rerank response"""
    candidate_id: int
    rank: int
    score: float
    percentile: float | None = None


class RankJobCandidatesResponse(BaseModel):
    """Response for reranking candidates for a job"""
    message: str
    rankings: list[RankingSummaryItem]
