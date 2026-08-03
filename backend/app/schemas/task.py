"""Pydantic schemas for async task APIs."""

from datetime import datetime
from pydantic import BaseModel, Field


class TaskEnqueueResponse(BaseModel):
    task_id: int
    status: str = "pending"
    message: str


class TaskStatusResponse(BaseModel):
    id: int
    task_type: str
    status: str
    payload: dict | None = None
    result: dict | None = None
    error: str | None = None
    attempts: int = 0
    created_at: datetime
    updated_at: datetime


class WorkerRunResponse(BaseModel):
    message: str
    task_id: int | None = None
    status: str | None = None
    queue_empty: bool = False
    details: str | None = None


class QueueHealthResponse(BaseModel):
    configured: bool
    available: bool
    message: str
    resume_queue_length: int | None = None
    evaluate_queue_length: int | None = None
    ranking_queue_length: int | None = None
    worker_task_timeout_seconds: int
    worker_max_attempts: int
    task_retention_days: int
