"""Pydantic schemas for Candidate-related operations"""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class CandidateCreate(BaseModel):
    """Schema for creating a new candidate"""
    job_id: int = Field(..., description="Associated job ID")
    name: str | None = Field(None, description="Candidate name")
    email: str | None = Field(None, description="Candidate email")


class ParsedResumeData(BaseModel):
    """Parsed resume information"""
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    years_experience: int | None = None
    experience_details: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)


class CandidateResponse(BaseModel):
    """Schema for candidate response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    years_experience: int | None = None
    is_parsed: bool = False
    parsing_confidence: float | None = None
    created_at: datetime


class CandidateWithEvaluation(CandidateResponse):
    """Candidate with evaluation results"""
    evaluation: dict | None = None
    ranking: int | None = None
    score: float | None = None
    strengths: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    transferable_skills: list[dict] = Field(default_factory=list)
    risks: list[dict] = Field(default_factory=list)
    interview_focus: list[str] = Field(default_factory=list)
