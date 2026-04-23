from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402
from app.core.storage import build_user_storage, ensure_user_storage  # noqa: E402
from app.database.session import AuthSessionLocal, initialize_auth_database, initialize_user_database  # noqa: E402
from app.models import User  # noqa: E402


BUSINESS_TABLES = [
    "detection_tasks",
    "detection_images",
    "detection_results",
    "warning_records",
]


def table_exists(connection: sqlite3.Connection, table_name: str, *, schema: str = "main") -> bool:
    row = connection.execute(
        f"SELECT name FROM {schema}.sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def copy_table(connection: sqlite3.Connection, table_name: str) -> int:
    if not table_exists(connection, table_name, schema="legacy"):
        return 0

    target_count = connection.execute(f"SELECT COUNT(*) FROM main.{table_name}").fetchone()[0]
    if target_count:
        raise RuntimeError(f"Target table {table_name} is not empty. Use a fresh user space for migration.")

    columns = [
        row[1]
        for row in connection.execute(f"PRAGMA legacy.table_info({table_name})").fetchall()
    ]
    if not columns:
        return 0

    column_sql = ", ".join(f'"{column}"' for column in columns)
    connection.execute(
        f"INSERT INTO main.{table_name} ({column_sql}) "
        f"SELECT {column_sql} FROM legacy.{table_name}"
    )
    return connection.execute(f"SELECT COUNT(*) FROM main.{table_name}").fetchone()[0]


def get_or_create_user(username: str, password: str) -> User:
    initialize_auth_database()
    db = AuthSessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if user:
            return user

        from uuid import uuid4

        user_uuid = str(uuid4())
        storage = build_user_storage(user_uuid)
        ensure_user_storage(storage)
        initialize_user_database(storage.db_path)

        user = User(
            username=username,
            password_hash=get_password_hash(password),
            user_uuid=user_uuid,
            user_db_path=str(storage.db_path),
            storage_root=str(storage.root),
            role="user",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


def migrate(args: argparse.Namespace) -> None:
    legacy_db = Path(args.legacy_db or settings.legacy_database_path).resolve()
    legacy_uploads = Path(args.legacy_uploads or settings.legacy_upload_dir).resolve()
    if not legacy_db.exists():
        raise FileNotFoundError(f"Legacy database does not exist: {legacy_db}")

    user = get_or_create_user(args.username.strip(), args.password)
    storage = build_user_storage(
        user.user_uuid,
        storage_root=user.storage_root,
        user_db_path=user.user_db_path,
    )
    ensure_user_storage(storage)
    initialize_user_database(storage.db_path)

    with sqlite3.connect(storage.db_path) as connection:
        connection.execute(f"ATTACH DATABASE ? AS legacy", (str(legacy_db),))
        copied = {}
        try:
            for table_name in BUSINESS_TABLES:
                copied[table_name] = copy_table(connection, table_name)
            connection.commit()
        finally:
            connection.execute("DETACH DATABASE legacy")

    if legacy_uploads.exists():
        shutil.copytree(legacy_uploads, storage.uploads_dir, dirs_exist_ok=True)

    print(f"Migrated legacy data into user: {user.username}")
    print(f"User UUID: {user.user_uuid}")
    print(f"Business DB: {storage.db_path}")
    print(f"Storage root: {storage.root}")
    for table_name, count in copied.items():
        print(f"- {table_name}: {count}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Migrate old single-database data into one isolated user space.")
    parser.add_argument("--username", default="legacy_admin", help="Target account username.")
    parser.add_argument("--password", required=True, help="Password for the target account if it must be created.")
    parser.add_argument("--legacy-db", default=None, help="Old light_inspector.db path.")
    parser.add_argument("--legacy-uploads", default=None, help="Old uploads directory path.")
    return parser


if __name__ == "__main__":
    migrate(build_parser().parse_args())
