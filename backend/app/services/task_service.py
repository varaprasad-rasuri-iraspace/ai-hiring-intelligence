"""Task service for async workflow persistence."""

from datetime import datetime, timezone, timedelta
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.task import Task


class TaskStatus:
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskType:
    CANDIDATE_EVALUATE = "candidate_evaluate"
    JOB_RANK = "job_rank"
    RESUME_PARSE = "resume_parse"


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, task_type: str, payload: dict | None = None) -> Task:
        task = Task(task_type=task_type, status=TaskStatus.PENDING, payload=payload)
        self.db.add(task)
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def get_task(self, task_id: int) -> Task | None:
        result = await self.db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    async def set_running(self, task: Task) -> Task:
        task.status = TaskStatus.RUNNING
        task.attempts = (task.attempts or 0) + 1
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def set_pending(self, task: Task) -> Task:
        task.status = TaskStatus.PENDING
        task.result = None
        task.error = None
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def set_completed(self, task: Task, result_data: dict | None = None) -> Task:
        task.status = TaskStatus.COMPLETED
        task.result = result_data
        task.error = None
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def set_failed(self, task: Task, error: str) -> Task:
        task.status = TaskStatus.FAILED
        task.error = error
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def cleanup_old_terminal_tasks(self, retention_days: int) -> int:
        if retention_days <= 0:
            return 0

        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        stmt = delete(Task).where(
            Task.status.in_([TaskStatus.COMPLETED, TaskStatus.FAILED]),
            Task.created_at < cutoff,
        )
        result = await self.db.execute(stmt)
        await self.db.flush()
        return result.rowcount or 0
