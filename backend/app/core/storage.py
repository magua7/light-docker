from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings


@dataclass(frozen=True)
class UserStorage:
    user_uuid: str
    root: Path
    db_path: Path
    uploads_dir: Path
    reports_dir: Path
    cache_dir: Path


def ensure_within_directory(child: Path, parent: Path) -> Path:
    resolved_child = child.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved_child.relative_to(resolved_parent)
    except ValueError as exc:
        raise ValueError(f"Path {resolved_child} is outside {resolved_parent}") from exc
    return resolved_child


def build_user_storage(
    user_uuid: str,
    *,
    storage_root: str | None = None,
    user_db_path: str | None = None,
) -> UserStorage:
    normalized_uuid = (user_uuid or "").strip()
    if not normalized_uuid:
        raise ValueError("user_uuid is required")

    base_root = settings.user_data_root.resolve()
    root = Path(storage_root) if storage_root else base_root / normalized_uuid
    if not root.is_absolute():
        root = base_root / root
    root = ensure_within_directory(root, base_root)

    db_path = Path(user_db_path) if user_db_path else root / "app.db"
    if not db_path.is_absolute():
        db_path = root / db_path
    db_path = ensure_within_directory(db_path, root)

    return UserStorage(
        user_uuid=normalized_uuid,
        root=root,
        db_path=db_path,
        uploads_dir=root / "uploads",
        reports_dir=root / "reports",
        cache_dir=root / "cache",
    )


def ensure_user_storage(storage: UserStorage) -> None:
    storage.root.mkdir(parents=True, exist_ok=True)
    storage.uploads_dir.mkdir(parents=True, exist_ok=True)
    storage.reports_dir.mkdir(parents=True, exist_ok=True)
    storage.cache_dir.mkdir(parents=True, exist_ok=True)
    storage.db_path.parent.mkdir(parents=True, exist_ok=True)
