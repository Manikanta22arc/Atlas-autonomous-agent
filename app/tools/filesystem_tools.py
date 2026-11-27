from pathlib import Path
from pypdf import PdfReader
from app.config import settings


def _resolve_safe_path(filename: str) -> Path:
    """Prevents directory traversal outside workspace/."""
    target = (settings.workspace_dir / filename).resolve()
    workspace_root = settings.workspace_dir.resolve()
    if workspace_root not in target.parents and target != workspace_root:
        raise PermissionError(f"Access denied outside workspace: {filename}")
    return target


def write_workspace_file(filename: str, content: str) -> str:
    """Writes text or Markdown content to a file inside workspace/."""
    target = _resolve_safe_path(filename)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Saved {filename} to workspace."


def read_workspace_file(filename: str) -> str:
    """Reads a text or PDF file from workspace/."""
    target = _resolve_safe_path(filename)
    if not target.exists():
        return f"File not found: {filename}"
    if target.suffix.lower() == ".pdf":
        reader = PdfReader(str(target))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return text[:12000]
    return target.read_text(encoding="utf-8")[:12000]


def list_workspace_files() -> str:
    """Lists all files currently inside workspace/."""
    files = [
        str(p.relative_to(settings.workspace_dir))
        for p in settings.workspace_dir.rglob("*")
        if p.is_file() and p.name != ".gitkeep"
    ]
    return ", ".join(files) if files else "Workspace is currently empty."