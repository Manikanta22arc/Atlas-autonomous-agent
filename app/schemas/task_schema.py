from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class CommandRequest(BaseModel):
    command: str = Field(..., min_length=1, description="Natural language instruction for Atlas")


class TaskRecord(BaseModel):
    task_id: str
    command: str
    status: TaskStatus = TaskStatus.QUEUED
    result: str | None = None
    error: str | None = None
    elapsed_seconds: float | None = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    completed_at: str | None = None
