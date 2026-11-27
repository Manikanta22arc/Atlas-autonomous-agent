import json
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware
from app.config import settings
from app.schemas.task_schema import CommandRequest, TaskRecord, TaskStatus
from app.services.execution_logger import AUDIT_LOG_PATH
from app.services.task_manager import TaskManager
from app.tools.filesystem_tools import _resolve_safe_path, read_workspace_file

ALLOWED_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]

app = FastAPI(title=settings.app_name, version="2.1.0")
# Blocks DNS-rebinding: only accept requests addressed to localhost
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
manager = TaskManager()
UI_PATH = Path(__file__).resolve().parent / "static" / "index.html"


class ModelUpdateRequest(BaseModel):
    model: str


def _is_system_file(rel_name: str) -> bool:
    rel = rel_name.replace("\\", "/")
    return rel == "atlas_audit.jsonl" or Path(rel).name.startswith("_")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/ui")


@app.get("/ui", include_in_schema=False)
def dashboard_ui() -> FileResponse:
    return FileResponse(UI_PATH)


@app.get("/health")
def health_check() -> dict:
    active = [t for t in manager.tasks.values() if t.status in {TaskStatus.QUEUED, TaskStatus.RUNNING}]
    return {
        "status": "online",
        "agent": settings.app_name,
        "model": manager.orchestrator.llm.models[0],
        "available_models": ALLOWED_MODELS,
        "agent_state": "running" if active else "idle",
        "active_tasks": len(active),
        "permissions": ["OS Fast-Path", "Workspace Sandbox", "Playwright Browser", "HITL Guardrails"],
    }


@app.post("/config/model")
def set_active_model(payload: ModelUpdateRequest) -> dict:
    selected = payload.model.strip()
    if selected not in ALLOWED_MODELS:
        raise HTTPException(status_code=400, detail=f"Unknown model: {selected}")
    existing = [m for m in manager.orchestrator.llm.models if m != selected]
    manager.orchestrator.llm.models = [selected, *existing]
    return {"active_model": selected, "fallback_chain": manager.orchestrator.llm.models}


@app.post("/command", response_model=TaskRecord)
def execute_command_sync(payload: CommandRequest) -> TaskRecord:
    return manager.run_sync(payload.command)


@app.post("/tasks/async", response_model=TaskRecord)
async def enqueue_command_async(payload: CommandRequest) -> TaskRecord:
    return await manager.enqueue_async(payload.command)


@app.get("/tasks", response_model=list[TaskRecord])
def list_tasks() -> list[TaskRecord]:
    return list(reversed(list(manager.tasks.values())))[:30]


@app.get("/tasks/{task_id}", response_model=TaskRecord)
def get_task_status(task_id: str) -> TaskRecord:
    record = manager.get_task(task_id)
    if not record:
        raise HTTPException(status_code=404, detail="Task ID not found.")
    return record


@app.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str) -> dict:
    record = manager.get_task(task_id)
    if not record:
        raise HTTPException(status_code=404, detail="Task ID not found.")
    if record.status in {TaskStatus.QUEUED, TaskStatus.RUNNING}:
        record.status = TaskStatus.FAILED
        record.error = "Cancelled by operator."
        record.completed_at = datetime.now().isoformat()
    return {"status": "cancelled", "task_id": task_id}


@app.post("/emergency-stop")
def emergency_stop() -> dict:
    stopped = 0
    for record in manager.tasks.values():
        if record.status in {TaskStatus.QUEUED, TaskStatus.RUNNING}:
            record.status = TaskStatus.FAILED
            record.error = "EMERGENCY STOP triggered by operator."
            record.completed_at = datetime.now().isoformat()
            stopped += 1
    return {"status": "halted", "tasks_stopped": stopped}


@app.get("/audit")
def get_audit_logs(limit: int = 100) -> list[dict]:
    limit = max(1, min(limit, 1000))
    if not AUDIT_LOG_PATH.exists():
        return []
    lines = AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
    entries = []
    for line in reversed(lines[-limit:]):
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


@app.get("/workspace/files")
def workspace_files_detailed(include_system: bool = False) -> list[dict]:
    items = []
    for p in sorted(settings.workspace_dir.rglob("*"), key=lambda x: x.stat().st_mtime, reverse=True):
        if not p.is_file() or p.name == ".gitkeep":
            continue
        rel = str(p.relative_to(settings.workspace_dir)).replace("\\", "/")
        is_system = _is_system_file(rel)
        if is_system and not include_system:
            continue
        stat = p.stat()
        items.append({
            "name": rel,
            "ext": p.suffix.lower().lstrip(".") or "txt",
            "size_bytes": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            "is_system": is_system,
        })
    return items


@app.get("/workspace/read")
def workspace_read(filename: str) -> dict:
    try:
        return {"filename": filename, "content": read_workspace_file(filename)}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found.")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@app.get("/workspace/download")
def workspace_download(filename: str) -> FileResponse:
    try:
        target = _resolve_safe_path(filename)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not target.exists():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(path=target, filename=target.name)


@app.delete("/workspace/file")
def workspace_delete(filename: str) -> dict:
    if _is_system_file(filename):
        raise HTTPException(status_code=403, detail="System files cannot be deleted.")
    try:
        target = _resolve_safe_path(filename)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not target.exists():
        raise HTTPException(status_code=404, detail="File not found.")
    target.unlink()
    return {"deleted": filename}
