"""Unit tests for async resume upload and worker processing."""

import io
import os
from types import SimpleNamespace

import pytest
from starlette.datastructures import UploadFile

# Provide required settings before importing app modules.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:password@localhost:5432/postgres",
)
os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app.api import resumes as resumes_api  # noqa: E402
from app.api import tasks as tasks_api  # noqa: E402
from app.services.task_service import TaskStatus, TaskType  # noqa: E402


class FakeCandidateService:
    """Minimal fake candidate service for upload tests."""

    def __init__(self, db):
        self.db = db

    async def create_candidate(self, *_args, **_kwargs):
        return SimpleNamespace(id=21, job_id=8)

    async def add_resume(self, *_args, **_kwargs):
        return SimpleNamespace(id=21)


class FakeTaskService:
    """Minimal fake task service for upload/worker tests."""

    def __init__(self, db):
        self.db = db
        self.tasks: dict[int, SimpleNamespace] = {}
        self.next_id = 1

    async def create_task(self, task_type, payload=None):
        task = SimpleNamespace(
            id=self.next_id,
            task_type=task_type,
            status=TaskStatus.PENDING,
            payload=payload or {},
            result=None,
            error=None,
            attempts=0,
        )
        self.tasks[task.id] = task
        self.next_id += 1
        return task

    async def get_task(self, task_id):
        return self.tasks.get(task_id)

    async def set_running(self, task):
        task.status = TaskStatus.RUNNING
        task.attempts = (task.attempts or 0) + 1
        return task

    async def set_pending(self, task):
        task.status = TaskStatus.PENDING
        task.result = None
        task.error = None
        return task

    async def set_completed(self, task, result_data=None):
        task.status = TaskStatus.COMPLETED
        task.result = result_data
        task.error = None
        return task

    async def set_failed(self, task, error):
        task.status = TaskStatus.FAILED
        task.error = error
        return task

    async def cleanup_old_terminal_tasks(self, retention_days):
        return 0


class FakeQueueService:
    """Minimal fake queue service for upload/worker tests."""

    def __init__(self):
        self.items = []
        self.lengths = {
            resumes_api.RESUME_PARSE_QUEUE_KEY: 0,
            tasks_api.EVALUATE_QUEUE_KEY: 0,
            tasks_api.RANKING_QUEUE_KEY: 0,
        }

    async def lpush(self, queue_key, value):
        self.items.insert(0, (queue_key, value))
        self.lengths[queue_key] = self.lengths.get(queue_key, 0) + 1

    async def rpop(self, queue_key):
        for idx, (key, value) in enumerate(self.items):
            if key == queue_key:
                self.items.pop(idx)
                self.lengths[queue_key] = max(0, self.lengths.get(queue_key, 0) - 1)
                return value
        return None

    async def llen(self, queue_key):
        return self.lengths.get(queue_key, 0)


class FakeSettings:
    """Minimal mutable settings object for queue health tests."""

    def __init__(self):
        self.upstash_redis_rest_url = "https://example.upstash.io"
        self.upstash_redis_rest_token = "test-token"
        self.worker_task_timeout_seconds = 180
        self.worker_max_attempts = 3
        self.task_retention_days = 7


class FakeResumeStorageService:
    """Minimal fake storage service for upload tests."""

    def __init__(self, storage_backend: str = "local"):
        self.stored = []
        self.deleted = []
        self.storage_backend = storage_backend

    async def store_resume(self, content, object_key, content_type=None):
        self.stored.append((content, object_key, content_type))
        return f"storage://{object_key}"

    async def materialize_resume(self, storage_ref):
        return storage_ref, False

    async def delete(self, storage_ref):
        self.deleted.append(storage_ref)


def _make_fake_candidate_service_that_records_backend():
    """Build a FakeCandidateService that captures the storage_backend kwarg."""
    received_kwargs: dict = {}

    class RecordingFakeCandidateService(FakeCandidateService):
        async def add_resume(self, *_args, **_kwargs):
            received_kwargs.update(_kwargs)
            return SimpleNamespace(id=21, storage_backend=_kwargs.get("storage_backend"))

    return RecordingFakeCandidateService, received_kwargs


@pytest.mark.asyncio
async def test_upload_resume_records_storage_backend(monkeypatch):
    """Phase 4: the upload route must persist the storage backend (e.g. 'supabase')."""
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf"])
    monkeypatch.setattr(resumes_api, "QueueService", FakeQueueService)
    monkeypatch.setattr(resumes_api, "TaskService", FakeTaskService)
    monkeypatch.setattr(resumes_api.uuid, "uuid4", lambda: "test-upload-id")

    Recorder, captured = _make_fake_candidate_service_that_records_backend()
    monkeypatch.setattr(resumes_api, "CandidateService", Recorder)

    fake_storage = FakeResumeStorageService(storage_backend="supabase")
    monkeypatch.setattr(resumes_api, "ResumeStorageService", lambda: fake_storage)

    upload_file = UploadFile(filename="candidate.pdf", file=io.BytesIO(b"resume content"))

    await resumes_api.upload_resume(job_id=8, file=upload_file, db=object())

    assert captured.get("storage_backend") == "supabase"


@pytest.mark.asyncio
async def test_upload_resume_defaults_to_local_when_storage_unconfigured(monkeypatch):
    """Phase 4: when storage isn't configured the row should record 'local'."""
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf"])
    monkeypatch.setattr(resumes_api, "QueueService", FakeQueueService)
    monkeypatch.setattr(resumes_api, "TaskService", FakeTaskService)
    monkeypatch.setattr(resumes_api.uuid, "uuid4", lambda: "test-upload-id")

    Recorder, captured = _make_fake_candidate_service_that_records_backend()
    monkeypatch.setattr(resumes_api, "CandidateService", Recorder)

    fake_storage = FakeResumeStorageService(storage_backend="local")
    monkeypatch.setattr(resumes_api, "ResumeStorageService", lambda: fake_storage)

    upload_file = UploadFile(filename="candidate.pdf", file=io.BytesIO(b"resume content"))

    await resumes_api.upload_resume(job_id=8, file=upload_file, db=object())

    assert captured.get("storage_backend") == "local"


@pytest.mark.asyncio
async def test_upload_resume_queues_async_task(monkeypatch):
    monkeypatch.setattr(resumes_api, "get_supported_extensions", lambda: [".pdf"])
    monkeypatch.setattr(resumes_api, "CandidateService", FakeCandidateService)
    monkeypatch.setattr(resumes_api, "TaskService", FakeTaskService)
    monkeypatch.setattr(resumes_api, "QueueService", FakeQueueService)
    monkeypatch.setattr(resumes_api, "ResumeStorageService", FakeResumeStorageService)
    monkeypatch.setattr(resumes_api.uuid, "uuid4", lambda: "test-upload-id")

    upload_file = UploadFile(filename="candidate.pdf", file=io.BytesIO(b"resume content"))

    response = await resumes_api.upload_resume(job_id=8, file=upload_file, db=object())

    assert response.candidate_id == 21
    assert response.task_id == 1
    assert response.status == "pending"
    assert response.message == "Resume parsing task queued."


@pytest.mark.asyncio
async def test_resume_worker_marks_task_completed(monkeypatch):
    fake_task_service = FakeTaskService(db=object())
    task = SimpleNamespace(
        id=1,
        task_type=TaskType.RESUME_PARSE,
        status=TaskStatus.PENDING,
        payload={"candidate_id": 21, "resume_id": 21},
        result=None,
        error=None,
        attempts=0,
    )
    fake_task_service.tasks[1] = task
    fake_queue = FakeQueueService()

    async def fake_run_resume_parsing(candidate_id, db):
        return {
            "candidate_id": candidate_id,
            "resume_id": 21,
            "status": "completed",
            "message": "Resume parsing completed.",
        }

    monkeypatch.setattr(tasks_api, "_run_resume_parsing", fake_run_resume_parsing)

    response = await tasks_api._process_task_record(fake_task_service, fake_queue, 1, db=object())

    assert response.status == TaskStatus.COMPLETED
    assert task.status == TaskStatus.COMPLETED
    assert task.attempts == 1
    assert task.result == {
        "candidate_id": 21,
        "resume_id": 21,
        "status": "completed",
        "message": "Resume parsing completed.",
    }


@pytest.mark.asyncio
async def test_queue_health_includes_resume_queue_length(monkeypatch):
    fake_queue = FakeQueueService()
    fake_queue.lengths[resumes_api.RESUME_PARSE_QUEUE_KEY] = 3
    fake_queue.lengths[tasks_api.EVALUATE_QUEUE_KEY] = 4
    fake_queue.lengths[tasks_api.RANKING_QUEUE_KEY] = 5

    monkeypatch.setattr(tasks_api, "QueueService", lambda: fake_queue)
    monkeypatch.setattr(tasks_api, "settings", FakeSettings())

    health = await tasks_api.queue_health()

    assert health.configured is True
    assert health.available is True
    assert health.resume_queue_length == 3
    assert health.evaluate_queue_length == 4
    assert health.ranking_queue_length == 5
