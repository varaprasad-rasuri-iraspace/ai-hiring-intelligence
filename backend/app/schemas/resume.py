"""Pydantic schemas for Resume-related operations"""

from pydantic import BaseModel, Field


class SupportedFormatsResponse(BaseModel):
    """Supported upload formats response"""
    supported_formats: list[str] = Field(default_factory=list)
    max_file_size_mb: int


class ResumeUploadResponse(BaseModel):
    """Async upload response for resume parsing tasks."""
    candidate_id: int
    task_id: int
    status: str = "pending"
    message: str
