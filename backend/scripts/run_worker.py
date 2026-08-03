"""Background worker for processing async tasks from Upstash queue."""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings
from app.services.queue_service import QueueService, QueueError
from app.services.task_service import TaskService, TaskStatus, TaskType
from app.database import get_db_context
from app.api.candidates import _run_candidate_evaluation, EVALUATE_QUEUE_KEY
from app.api.rankings import _run_job_ranking, RANKING_QUEUE_KEY
from app.api.resumes import _run_resume_parsing, RESUME_PARSE_QUEUE_KEY

settings = get_settings()
logger = logging.getLogger(__name__)


class WorkerConfig:
    """Configuration for the worker."""
    poll_interval_seconds: float = 5.0
    max_tasks_per_batch: int = 10
    shutdown_timeout_seconds: float = 30.0


class BackgroundWorker:
    """
    Background worker that polls Upstash Redis queue and processes tasks.
    
    Usage:
        worker = BackgroundWorker()
        await worker.run()
    """
    
    def __init__(self, config: WorkerConfig | None = None):
        self.config = config or WorkerConfig()
        self.queue = QueueService()
        self.running = False
        self._shutdown_event = asyncio.Event()
    
    async def _pop_next_task(self) -> tuple[str | None, str | None]:
        """Pop the next task from any queue (priority order)."""
        # Check queues in priority order
        task_id_raw = await self.queue.rpop(RESUME_PARSE_QUEUE_KEY)
        if task_id_raw is not None:
            return task_id_raw, RESUME_PARSE_QUEUE_KEY
        
        task_id_raw = await self.queue.rpop(EVALUATE_QUEUE_KEY)
        if task_id_raw is not None:
            return task_id_raw, EVALUATE_QUEUE_KEY
        
        task_id_raw = await self.queue.rpop(RANKING_QUEUE_KEY)
        if task_id_raw is not None:
            return task_id_raw, RANKING_QUEUE_KEY
        
        return None, None
    
    async def _process_resume_parse(self, task_id: int) -> bool:
        """Process a resume parsing task."""
        logger.info(f"Processing resume parse task: {task_id}")
        
        async with get_db_context() as db:
            from app.services.task_service import TaskService
            task_service = TaskService(db)
            task = await task_service.get_task(task_id)
            
            if task is None:
                logger.warning(f"Task {task_id} not found")
                return True  # Mark as handled
            
            await task_service.set_running(task)
            
            try:
                candidate_id = (task.payload or {}).get("candidate_id")
                if not isinstance(candidate_id, int):
                    await task_service.set_failed(task, "Invalid candidate_id")
                    return True
                
                result = await asyncio.wait_for(
                    _run_resume_parsing(candidate_id=candidate_id, db=db),
                    timeout=settings.worker_task_timeout_seconds,
                )
                
                await task_service.set_completed(task, result)
                logger.info(f"Resume parse task {task_id} completed")
                return True
                
            except asyncio.TimeoutError:
                logger.error(f"Resume parse task {task_id} timed out")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(RESUME_PARSE_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, "Timeout after max attempts")
                return True
                
            except Exception as e:
                logger.error(f"Resume parse task {task_id} failed: {e}")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(RESUME_PARSE_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, str(e))
                return True
    
    async def _process_evaluate(self, task_id: int) -> bool:
        """Process a candidate evaluation task."""
        logger.info(f"Processing evaluate task: {task_id}")
        
        async with get_db_context() as db:
            from app.services.task_service import TaskService
            task_service = TaskService(db)
            task = await task_service.get_task(task_id)
            
            if task is None:
                logger.warning(f"Task {task_id} not found")
                return True
            
            await task_service.set_running(task)
            
            try:
                candidate_id = (task.payload or {}).get("candidate_id")
                if not isinstance(candidate_id, int):
                    await task_service.set_failed(task, "Invalid candidate_id")
                    return True
                
                result = await asyncio.wait_for(
                    _run_candidate_evaluation(candidate_id=candidate_id, db=db),
                    timeout=settings.worker_task_timeout_seconds,
                )
                
                await task_service.set_completed(task, result.model_dump())
                logger.info(f"Evaluate task {task_id} completed")
                return True
                
            except asyncio.TimeoutError:
                logger.error(f"Evaluate task {task_id} timed out")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(EVALUATE_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, "Timeout after max attempts")
                return True
                
            except Exception as e:
                logger.error(f"Evaluate task {task_id} failed: {e}")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(EVALUATE_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, str(e))
                return True
    
    async def _process_ranking(self, task_id: int) -> bool:
        """Process a job ranking task."""
        logger.info(f"Processing ranking task: {task_id}")
        
        async with get_db_context() as db:
            from app.services.task_service import TaskService
            task_service = TaskService(db)
            task = await task_service.get_task(task_id)
            
            if task is None:
                logger.warning(f"Task {task_id} not found")
                return True
            
            await task_service.set_running(task)
            
            try:
                job_id = (task.payload or {}).get("job_id")
                if not isinstance(job_id, int):
                    await task_service.set_failed(task, "Invalid job_id")
                    return True
                
                result = await asyncio.wait_for(
                    _run_job_ranking(job_id=job_id, db=db),
                    timeout=settings.worker_task_timeout_seconds,
                )
                
                await task_service.set_completed(task, result.model_dump())
                logger.info(f"Ranking task {task_id} completed")
                return True
                
            except asyncio.TimeoutError:
                logger.error(f"Ranking task {task_id} timed out")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(RANKING_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, "Timeout after max attempts")
                return True
                
            except Exception as e:
                logger.error(f"Ranking task {task_id} failed: {e}")
                if task.attempts < settings.worker_max_attempts:
                    await task_service.set_pending(task)
                    await self.queue.lpush(RANKING_QUEUE_KEY, str(task_id))
                else:
                    await task_service.set_failed(task, str(e))
                return True
    
    async def _process_task(self, task_id: int, queue_key: str) -> bool:
        """Process a task based on its queue."""
        if queue_key == RESUME_PARSE_QUEUE_KEY:
            return await self._process_resume_parse(task_id)
        elif queue_key == EVALUATE_QUEUE_KEY:
            return await self._process_evaluate(task_id)
        elif queue_key == RANKING_QUEUE_KEY:
            return await self._process_ranking(task_id)
        else:
            logger.warning(f"Unknown queue: {queue_key}")
            return True
    
    async def _poll_once(self) -> int:
        """Poll the queue once and process available tasks."""
        processed = 0
        
        try:
            task_id_raw, queue_key = await self._pop_next_task()
            
            while task_id_raw is not None and processed < self.config.max_tasks_per_batch:
                try:
                    task_id = int(task_id_raw)
                    await self._process_task(task_id, queue_key)
                    processed += 1
                except ValueError:
                    logger.warning(f"Invalid task ID: {task_id_raw}")
                
                # Get next task
                task_id_raw, queue_key = await self._pop_next_task()
                
        except QueueError as e:
            logger.warning(f"Queue error: {e}")
        
        return processed
    
    async def run(self) -> None:
        """Run the worker loop."""
        logger.info("=" * 60)
        logger.info("Background Worker Started")
        logger.info(f"Poll interval: {self.config.poll_interval_seconds}s")
        logger.info(f"Max tasks per batch: {self.config.max_tasks_per_batch}")
        logger.info("=" * 60)
        
        self.running = True
        tasks_processed = 0
        
        while self.running and not self._shutdown_event.is_set():
            try:
                processed = await self._poll_once()
                tasks_processed += processed
                
                if processed > 0:
                    logger.info(f"Processed {processed} tasks (total: {tasks_processed})")
                
                # Wait before next poll
                await asyncio.sleep(self.config.poll_interval_seconds)
                
            except Exception as e:
                logger.error(f"Worker error: {e}")
                await asyncio.sleep(5)
        
        logger.info(f"Worker shutting down. Processed {tasks_processed} tasks total.")
    
    def stop(self) -> None:
        """Signal the worker to stop."""
        logger.info("Worker stop requested")
        self.running = False
        self._shutdown_event.set()


async def main():
    """Main entry point for the worker."""
    import signal
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    worker = BackgroundWorker()
    
    # Handle graceful shutdown
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        worker.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())