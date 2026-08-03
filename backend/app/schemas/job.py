"""Pydantic schemas for Job-related operations"""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class JDAnalysisResult(BaseModel):
    """Result from JD Understanding Agent"""
    role: str | None = Field(None, description="Extracted role/title")
    required_skills: list[str] = Field(default_factory=list, description="Required skills")
    optional_skills: list[str] = Field(default_factory=list, description="Optional/nice-to-have skills")
    experience_level: str | None = Field(None, description="Required experience level")
    seniority: str | None = Field(None, description="Seniority level (Junior/Mid/Senior/Lead)")
    domain: str | None = Field(None, description="Industry domain")


class JobCreate(BaseModel):
    """Schema for creating a new job"""
    title: str = Field(..., min_length=1, max_length=255, description="Job title")
    description: str = Field(..., min_length=10, description="Job description text")


class JobResponse(BaseModel):
    """Schema for job response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    role: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    optional_skills: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    seniority: str | None = None
    domain: str | None = None
    is_analyzed: bool = False
    created_at: datetime


class JobAnalyzedResponse(BaseModel):
    """Schema for analyzed job response - matches frontend expectation"""
    model_config = ConfigDict(from_attributes=True)

    job: JobResponse
    analysis: JDAnalysisResult | None = None
