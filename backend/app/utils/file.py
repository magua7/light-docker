from __future__ import annotations

import shutil
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from fastapi import HTTPException, UploadFile


def _safe_name(value: str, *, fallback: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in value)
    cleaned = cleaned.strip("._-")
    return cleaned or fallback


def _ensure_child_path(child: Path, parent: Path) -> Path:
    resolved_child = child.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved_child.relative_to(resolved_parent)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="文件不存在") from exc
    return resolved_child


def save_upload_file(
    upload_file: UploadFile,
    task_no: str,
    direction: str,
    *,
    upload_dir: Path,
) -> dict:
    suffix = Path(upload_file.filename or "").suffix or ".jpg"
    safe_task_no = _safe_name(task_no, fallback=f"task_{uuid4().hex[:8]}")
    safe_direction = _safe_name(direction, fallback="image")
    relative_dir = Path(safe_task_no)
    absolute_dir = _ensure_child_path(upload_dir / relative_dir, upload_dir)
    absolute_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{safe_direction}_{uuid4().hex[:8]}{suffix.lower()}"
    absolute_path = _ensure_child_path(absolute_dir / filename, upload_dir)

    with absolute_path.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

    relative_path = relative_dir / filename
    return {
        "file_path": relative_path.as_posix(),
        "absolute_path": absolute_path.as_posix(),
        "original_name": upload_file.filename or filename,
    }


def build_file_url(relative_path: str, *, category: str = "uploads") -> str:
    safe_category = _safe_name(category, fallback="uploads")
    path = Path(relative_path)
    encoded_path = "/".join(quote(part) for part in path.parts if part not in {"", "."})
    return f"/api/files/{safe_category}/{encoded_path}"


def resolve_user_file(root_dir: Path, relative_path: str) -> Path:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise HTTPException(status_code=404, detail="文件不存在")

    target = _ensure_child_path(root_dir / candidate, root_dir)
    if not target.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return target


def remove_task_upload_dir(task_no: str, *, upload_dir: Path) -> bool:
    safe_task_no = _safe_name(task_no, fallback="")
    if not safe_task_no:
        return True

    target_dir = _ensure_child_path(upload_dir / safe_task_no, upload_dir)
    if not target_dir.exists():
        return True

    shutil.rmtree(target_dir, ignore_errors=True)
    return not target_dir.exists()
