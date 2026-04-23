from __future__ import annotations

from pathlib import Path
from threading import RLock
from uuid import uuid4

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.storage import build_user_storage, ensure_user_storage, ensure_within_directory
from app.models.detection_image import DetectionImage
from app.models.detection_result import DetectionResult
from app.models.detection_task import DetectionTask
from app.models.user import User
from app.models.warning_record import WarningRecord


def _sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


def _create_sqlite_engine(path: Path) -> Engine:
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        _sqlite_url(path),
        connect_args={"check_same_thread": False},
        poolclass=NullPool,
        future=True,
    )


auth_engine = _create_sqlite_engine(settings.auth_db_path)

AuthSessionLocal = sessionmaker(
    bind=auth_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

_user_engine_cache: dict[str, Engine] = {}
_user_sessionmaker_cache: dict[str, sessionmaker] = {}
_user_engine_lock = RLock()

BUSINESS_TABLES = [
    DetectionTask.__table__,
    DetectionImage.__table__,
    DetectionResult.__table__,
    WarningRecord.__table__,
]


def _create_business_schema(engine: Engine) -> None:
    for table in BUSINESS_TABLES:
        table.create(bind=engine, checkfirst=True)


def _ensure_auth_columns(engine: Engine) -> None:
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("users")}
    column_sql = {
        "user_uuid": "ALTER TABLE users ADD COLUMN user_uuid VARCHAR(36)",
        "user_db_path": "ALTER TABLE users ADD COLUMN user_db_path VARCHAR(500)",
        "storage_root": "ALTER TABLE users ADD COLUMN storage_root VARCHAR(500)",
        "role": "ALTER TABLE users ADD COLUMN role VARCHAR(32) DEFAULT 'user'",
        "is_active": "ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1",
        "last_login_at": "ALTER TABLE users ADD COLUMN last_login_at DATETIME",
    }

    with engine.begin() as connection:
        for column_name, ddl in column_sql.items():
            if column_name not in existing_columns:
                connection.execute(text(ddl))

        rows = connection.execute(
            text("SELECT id, user_uuid FROM users WHERE user_uuid IS NULL OR user_uuid = ''")
        ).mappings()
        for row in rows:
            connection.execute(
                text("UPDATE users SET user_uuid = :user_uuid WHERE id = :id"),
                {"user_uuid": str(uuid4()), "id": row["id"]},
            )

        rows = connection.execute(
            text(
                "SELECT id, user_uuid, user_db_path, storage_root "
                "FROM users WHERE user_db_path IS NULL OR user_db_path = '' "
                "OR storage_root IS NULL OR storage_root = ''"
            )
        ).mappings()
        for row in rows:
            storage = build_user_storage(str(row["user_uuid"]))
            ensure_user_storage(storage)
            initialize_user_database(storage.db_path)
            connection.execute(
                text(
                    "UPDATE users SET user_db_path = :user_db_path, storage_root = :storage_root "
                    "WHERE id = :id"
                ),
                {
                    "user_db_path": str(storage.db_path),
                    "storage_root": str(storage.root),
                    "id": row["id"],
                },
            )

        connection.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_user_uuid ON users(user_uuid)")
        )


def initialize_auth_database() -> None:
    User.__table__.create(bind=auth_engine, checkfirst=True)
    _ensure_auth_columns(auth_engine)


def initialize_user_database(db_path: Path | str) -> None:
    path = Path(db_path)
    if not path.is_absolute():
        path = settings.user_data_root / path
    path = ensure_within_directory(path, settings.user_data_root)
    engine = _create_sqlite_engine(path)
    try:
        _create_business_schema(engine)
    finally:
        engine.dispose()


def get_user_engine(db_path: Path | str) -> Engine:
    path = Path(db_path)
    if not path.is_absolute():
        path = settings.user_data_root / path
    path = ensure_within_directory(path, settings.user_data_root)
    cache_key = str(path)

    with _user_engine_lock:
        engine = _user_engine_cache.get(cache_key)
        if engine is None:
            engine = _create_sqlite_engine(path)
            _create_business_schema(engine)
            _user_engine_cache[cache_key] = engine
        return engine


def get_user_sessionmaker(db_path: Path | str) -> sessionmaker:
    path = Path(db_path)
    if not path.is_absolute():
        path = settings.user_data_root / path
    path = ensure_within_directory(path, settings.user_data_root)
    cache_key = str(path)

    with _user_engine_lock:
        maker = _user_sessionmaker_cache.get(cache_key)
        if maker is None:
            maker = sessionmaker(
                bind=get_user_engine(path),
                autoflush=False,
                autocommit=False,
                expire_on_commit=False,
            )
            _user_sessionmaker_cache[cache_key] = maker
        return maker


def get_auth_db():
    db = AuthSessionLocal()
    try:
        yield db
    finally:
        db.close()


def dispose_database_engines() -> None:
    auth_engine.dispose()
    with _user_engine_lock:
        for engine in _user_engine_cache.values():
            engine.dispose()
        _user_engine_cache.clear()
        _user_sessionmaker_cache.clear()
