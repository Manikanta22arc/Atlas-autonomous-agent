import asyncio
import time
import uuid
from datetime import datetime
from app.agent.orchestrator import AtlasOrchestrator
from app.schemas.task_schema import TaskRecord, TaskStatus


class TaskManager:
    """Manages synchronous and background asynchronous execution of Atlas tasks."""

    def __init__(self) -> None:
        self.orchestrator = AtlasOrchestrator()
        self.tasks: dict[str, TaskRecord] = {}

    def run_sync(self, command: str) -> TaskRecord:
        task_id = uuid.uuid4().hex[:10]
        record = TaskRecord(task_id=task_id, command=command, status=TaskStatus.RUNNING)
        self.tasks[task_id] = record
        t0 = time.perf_counter()
        try:
            reply = self.orchestrator.handle_command(command, source="api_sync")
            record.status = TaskStatus.COMPLETED
            record.result = reply
        except Exception as exc:
            record.status = TaskStatus.FAILED
            record.error = str(exc)
        finally:
            record.elapsed_seconds = round(time.perf_counter() - t0, 3)
            record.completed_at = datetime.now().isoformat()
        return record

    async def enqueue_async(self, command: str) -> TaskRecord:
        task_id = uuid.uuid4().hex[:10]
        record = TaskRecord(task_id=task_id, command=command, status=TaskStatus.QUEUED)
        self.tasks[task_id] = record
        asyncio.create_task(self._execute_background(record))
        return record

    async def _execute_background(self, record: TaskRecord) -> None:
        record.status = TaskStatus.RUNNING
        t0 = time.perf_counter()
        try:
            reply = await asyncio.to_thread(
                self.orchestrator.handle_command, record.command, "api_async"
            )
            record.status = TaskStatus.COMPLETED
            record.result = reply
        except Exception as exc:
            record.status = TaskStatus.FAILED
            record.error = str(exc)
        finally:
            record.elapsed_seconds = round(time.perf_counter() - t0, 3)
            record.completed_at = datetime.now().isoformat()

    def get_task(self, task_id: str) -> TaskRecord | None:
        return self.tasks.get(task_id)
