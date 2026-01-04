import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Callable, Any
from enum import Enum
import uuid
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    id: str
    name: str
    status: TaskStatus = TaskStatus.QUEUED
    progress: float = 0.0
    result: Any = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: dict = field(default_factory=dict)


class BackgroundTaskManager:

    def __init__(self, max_workers: int = 2):
        self.max_workers = max_workers
        self._tasks: Dict[str, Task] = {}
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._running_futures: Dict[str, asyncio.Future] = {}
        self._callbacks: Dict[str, Callable] = {}

    def create_task(self, name: str, metadata: Optional[dict] = None) -> Task:
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            name=name,
            metadata=metadata or {},
        )
        self._tasks[task_id] = task
        return task

    async def run_async(
        self,
        task_id: str,
        coroutine: asyncio.coroutines,
        on_progress: Optional[Callable[[float], None]] = None,
        on_complete: Optional[Callable[[Any], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
    ) -> None:
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self._tasks[task_id]
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now()

        try:
            result = await coroutine
            task.result = result
            task.status = TaskStatus.COMPLETED
            task.progress = 1.0

            if on_complete:
                on_complete(result)

        except asyncio.CancelledError:
            task.status = TaskStatus.CANCELLED
            raise
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            logger.exception(f"Task {task_id} failed: {e}")

            if on_error:
                on_error(e)
        finally:
            task.completed_at = datetime.now()

    def submit(
        self,
        name: str,
        func: Callable,
        *args,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        **kwargs,
    ) -> Task:
        task = self.create_task(name)

        def run_and_update():
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now()
            try:
                result = func(*args, **kwargs)
                task.result = result
                task.status = TaskStatus.COMPLETED
                task.progress = 1.0
                if on_complete:
                    on_complete(result)
                return result
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                if on_error:
                    on_error(e)
                raise
            finally:
                task.completed_at = datetime.now()

        future = self._executor.submit(run_and_update)
        self._running_futures[task.id] = future

        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    def get_all_tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def get_running_tasks(self) -> list[Task]:
        return [t for t in self._tasks.values() if t.status == TaskStatus.RUNNING]

    def cancel_task(self, task_id: str) -> bool:
        if task_id in self._running_futures:
            future = self._running_futures[task_id]
            cancelled = future.cancel()
            if cancelled:
                task = self._tasks[task_id]
                task.status = TaskStatus.CANCELLED
            return cancelled
        return False

    def clear_completed(self) -> int:
        completed = [
            tid for tid, task in self._tasks.items()
            if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)
        ]
        for tid in completed:
            del self._tasks[tid]
            if tid in self._running_futures:
                del self._running_futures[tid]
        return len(completed)

    def update_progress(self, task_id: str, progress: float) -> None:
        if task_id in self._tasks:
            self._tasks[task_id].progress = min(max(progress, 0.0), 1.0)

    def shutdown(self, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()
