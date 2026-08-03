"""Task APIs for async workflow status and worker processing."""

import asyncio
import logging
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.config import get_settings
from app.services.task_service import TaskService, TaskStatus, TaskType
from app.services.queue_service import QueueService, QueueError
from app.schemas.task import TaskStatusResponse, WorkerRunResponse, QueueHealthResponse
from app.api.candidates import _run_candidate_evaluation, EVALUATE_QUEUE_KEY
from app.api.rankings import _run_job_ranking, RANKING_QUEUE_KEY
from app.api.resumes import _run_resume_parsing, RESUME_PARSE_QUEUE_KEY

router = APIRouter(prefix="/tasks", tags=["tasks"])
logger = logging.getLogger(__name__)
settings = get_settings()


def _is_retryable_worker_exception(exc: Exception | HTTPException) -> bool:
    if isinstance(exc, asyncio.TimeoutError):
        return True
    if isinstance(exc, HTTPException):
        return exc.status_code >= 500
    return True


async def _requeue_for_retry(
    queue: QueueService,
    task_service: TaskService,
    task,
    queue_key: str,
    message: str,
) -> WorkerRunResponse:
    await task_service.set_pending(task)
    try:
        await queue.lpush(queue_key, str(task.id))
    except QueueError:
        await task_service.set_failed(task, "Queue unavailable during retry.")
        return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)

    return WorkerRunResponse(
        message=message,
        task_id=task.id,
        status=TaskStatus.PENDING,
        queue_empty=False,
        details=f"attempt:{task.attempts}",
    )


async def _pop_next_task(queue: QueueService) -> tuple[str | None, str | None]:
    task_id_raw = await queue.rpop(RESUME_PARSE_QUEUE_KEY)
    if task_id_raw is not None:
        return task_id_raw, RESUME_PARSE_QUEUE_KEY

    task_id_raw = await queue.rpop(EVALUATE_QUEUE_KEY)
    if task_id_raw is not None:
        return task_id_raw, EVALUATE_QUEUE_KEY

    task_id_raw = await queue.rpop(RANKING_QUEUE_KEY)
    if task_id_raw is not None:
        return task_id_raw, RANKING_QUEUE_KEY

    return None, None


async def _process_task_record(
    task_service: TaskService,
    queue: QueueService,
    task_id: int,
    db: AsyncSession,
) -> WorkerRunResponse:
    task = await task_service.get_task(task_id)
    if task is None:
        logger.info("Skipping stale task id: %s", task_id)
        return WorkerRunResponse(message="Skipped stale task id", task_id=task_id, status="missing")

    if task.task_type == TaskType.CANDIDATE_EVALUATE:
        await task_service.set_running(task)

        candidate_id = (task.payload or {}).get("candidate_id")
        if not isinstance(candidate_id, int):
            await task_service.set_failed(task, "Invalid candidate_id payload.")
            return WorkerRunResponse(message="Invalid payload", task_id=task_id, status=TaskStatus.FAILED)

        try:
            result = await asyncio.wait_for(
                _run_candidate_evaluation(candidate_id=candidate_id, db=db),
                timeout=settings.worker_task_timeout_seconds,
            )
            await task_service.set_completed(task, result.model_dump())
            return WorkerRunResponse(message="Task completed", task_id=task.id, status=TaskStatus.COMPLETED)
        except HTTPException as e:
            retryable = _is_retryable_worker_exception(e)
            if retryable and task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    EVALUATE_QUEUE_KEY,
                    "Task requeued for retry",
                )
            await task_service.set_failed(task, e.detail if isinstance(e.detail, str) else "Task failed.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)
        except asyncio.TimeoutError:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    EVALUATE_QUEUE_KEY,
                    "Task timed out and was requeued",
                )
            await task_service.set_failed(task, "Task timed out during evaluation.")
            return WorkerRunResponse(message="Task timed out", task_id=task.id, status=TaskStatus.FAILED)
        except Exception:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    EVALUATE_QUEUE_KEY,
                    "Task failed and was requeued",
                )
            await task_service.set_failed(task, "Unexpected worker failure.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)

    if task.task_type == TaskType.JOB_RANK:
        await task_service.set_running(task)

        job_id = (task.payload or {}).get("job_id")
        if not isinstance(job_id, int):
            await task_service.set_failed(task, "Invalid job_id payload.")
            return WorkerRunResponse(message="Invalid payload", task_id=task_id, status=TaskStatus.FAILED)

        try:
            result = await asyncio.wait_for(
                _run_job_ranking(job_id=job_id, db=db),
                timeout=settings.worker_task_timeout_seconds,
            )
            await task_service.set_completed(task, result.model_dump())
            return WorkerRunResponse(message="Ranking task completed", task_id=task.id, status=TaskStatus.COMPLETED)
        except HTTPException as e:
            retryable = _is_retryable_worker_exception(e)
            if retryable and task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RANKING_QUEUE_KEY,
                    "Ranking task requeued for retry",
                )
            await task_service.set_failed(task, e.detail if isinstance(e.detail, str) else "Task failed.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)
        except asyncio.TimeoutError:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RANKING_QUEUE_KEY,
                    "Ranking task timed out and was requeued",
                )
            await task_service.set_failed(task, "Task timed out during ranking.")
            return WorkerRunResponse(message="Task timed out", task_id=task.id, status=TaskStatus.FAILED)
        except Exception:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RANKING_QUEUE_KEY,
                    "Ranking task failed and was requeued",
                )
            await task_service.set_failed(task, "Unexpected worker failure.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)

    if task.task_type == TaskType.RESUME_PARSE:
        await task_service.set_running(task)

        candidate_id = (task.payload or {}).get("candidate_id")
        if not isinstance(candidate_id, int):
            await task_service.set_failed(task, "Invalid candidate_id payload.")
            return WorkerRunResponse(message="Invalid payload", task_id=task_id, status=TaskStatus.FAILED)

        try:
            result = await asyncio.wait_for(
                _run_resume_parsing(candidate_id=candidate_id, db=db),
                timeout=settings.worker_task_timeout_seconds,
            )
            await task_service.set_completed(task, result)
            return WorkerRunResponse(message="Resume task completed", task_id=task.id, status=TaskStatus.COMPLETED)
        except HTTPException as e:
            retryable = _is_retryable_worker_exception(e)
            if retryable and task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RESUME_PARSE_QUEUE_KEY,
                    "Resume task requeued for retry",
                )
            await task_service.set_failed(task, e.detail if isinstance(e.detail, str) else "Task failed.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)
        except asyncio.TimeoutError:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RESUME_PARSE_QUEUE_KEY,
                    "Resume task timed out and was requeued",
                )
            await task_service.set_failed(task, "Task timed out during resume parsing.")
            return WorkerRunResponse(message="Task timed out", task_id=task.id, status=TaskStatus.FAILED)
        except Exception:
            if task.attempts < settings.worker_max_attempts:
                return await _requeue_for_retry(
                    queue,
                    task_service,
                    task,
                    RESUME_PARSE_QUEUE_KEY,
                    "Resume task failed and was requeued",
                )
            await task_service.set_failed(task, "Unexpected worker failure.")
            return WorkerRunResponse(message="Task failed", task_id=task.id, status=TaskStatus.FAILED)

    await task_service.set_failed(task, "Unsupported task type.")
    return WorkerRunResponse(message="Unsupported task type", task_id=task_id, status=TaskStatus.FAILED)


@router.get("/health", response_model=QueueHealthResponse)
async def queue_health():
    queue = QueueService()
    configured = bool(settings.upstash_redis_rest_url and settings.upstash_redis_rest_token)
    if not configured:
        return QueueHealthResponse(
            configured=False,
            available=False,
            message="Upstash queue is not configured.",
            resume_queue_length=None,
            worker_task_timeout_seconds=settings.worker_task_timeout_seconds,
            worker_max_attempts=settings.worker_max_attempts,
            task_retention_days=settings.task_retention_days,
        )

    try:
        resume_queue_length = await queue.llen(RESUME_PARSE_QUEUE_KEY)
        evaluate_queue_length = await queue.llen(EVALUATE_QUEUE_KEY)
        ranking_queue_length = await queue.llen(RANKING_QUEUE_KEY)
        return QueueHealthResponse(
            configured=True,
            available=True,
            message="Queue is available.",
            resume_queue_length=resume_queue_length,
            evaluate_queue_length=evaluate_queue_length,
            ranking_queue_length=ranking_queue_length,
            worker_task_timeout_seconds=settings.worker_task_timeout_seconds,
            worker_max_attempts=settings.worker_max_attempts,
            task_retention_days=settings.task_retention_days,
        )
    except QueueError:
        return QueueHealthResponse(
            configured=True,
            available=False,
            message="Queue is configured but unavailable.",
            resume_queue_length=None,
            worker_task_timeout_seconds=settings.worker_task_timeout_seconds,
            worker_max_attempts=settings.worker_max_attempts,
            task_retention_days=settings.task_retention_days,
        )


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: int, db: AsyncSession = Depends(get_db)):
    service = TaskService(db)
    task = await service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskStatusResponse(
        id=task.id,
        task_type=task.task_type,
        status=task.status,
        payload=task.payload,
        result=task.result,
        error=task.error,
        attempts=task.attempts,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.post("/worker/process-evaluate-next", response_model=WorkerRunResponse)
async def process_next_evaluate_task(
    db: AsyncSession = Depends(get_db),
    x_health_check_token: str | None = Header(default=None),
):
    """Worker endpoint to process one queued evaluation task."""
    if not settings.health_check_token:
        raise HTTPException(status_code=503, detail="Worker token not configured")
    if x_health_check_token != settings.health_check_token:
        raise HTTPException(status_code=401, detail="Unauthorized worker request")

    queue = QueueService()
    task_service = TaskService(db)
    response = WorkerRunResponse(message="No queued tasks", queue_empty=True)
    try:
        skipped = 0
        task_id_raw, _ = await _pop_next_task(queue)
    except QueueError:
        raise HTTPException(status_code=503, detail="Queue unavailable")

    while task_id_raw is not None:
        try:
            task_id = int(task_id_raw)
        except ValueError:
            skipped += 1
            logger.warning("Invalid task id in queue: %s", task_id_raw)
            if skipped >= 10:
                response = WorkerRunResponse(
                    message="Skipped too many invalid task ids",
                    queue_empty=False,
                    details=f"skipped:{skipped}",
                )
                break
        else:
            response = await _process_task_record(task_service, queue, task_id, db)
            if response.status != "missing":
                break

        task_id_raw, _ = await _pop_next_task(queue)

    cleaned = await task_service.cleanup_old_terminal_tasks(settings.task_retention_days)
    if cleaned:
        logger.info("Cleaned up %s old terminal tasks", cleaned)

    return response
