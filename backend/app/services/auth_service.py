from __future__ import annotations

import logging
import shutil
from datetime import datetime
from uuid import uuid4

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)
from app.core.storage import UserStorage, build_user_storage, ensure_user_storage
from app.database.session import (
    get_auth_db,
    get_user_sessionmaker,
    initialize_user_database,
)
from app.models import User


logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


class AuthService:
    def register(self, db: Session, username: str, password: str) -> dict:
        normalized_username = username.strip()
        if not normalized_username:
            raise HTTPException(status_code=400, detail="请输入用户名")

        exists = db.query(User).filter(User.username == normalized_username).first()
        if exists:
            raise HTTPException(status_code=400, detail="用户名已存在，请更换后重试")

        user_uuid = str(uuid4())
        storage = build_user_storage(user_uuid)
        created_storage = False

        try:
            ensure_user_storage(storage)
            created_storage = True
            initialize_user_database(storage.db_path)

            user = User(
                username=normalized_username,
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
        except SQLAlchemyError as exc:
            db.rollback()
            if created_storage:
                shutil.rmtree(storage.root, ignore_errors=True)
            logger.exception("Auth register failed username=%s", normalized_username)
            raise HTTPException(status_code=500, detail="注册失败，请稍后重试") from exc
        except Exception as exc:
            db.rollback()
            if created_storage:
                shutil.rmtree(storage.root, ignore_errors=True)
            logger.exception("User space initialization failed username=%s", normalized_username)
            raise HTTPException(status_code=500, detail="用户空间初始化失败，请稍后重试") from exc

        logger.info(
            "Auth register success username=%s user_uuid=%s",
            normalized_username,
            user.user_uuid,
        )
        return self.serialize_user(user)

    def login(self, db: Session, username: str, password: str) -> dict:
        normalized_username = username.strip()
        logger.info("Auth login request received username=%s", normalized_username)

        user = db.query(User).filter(User.username == normalized_username).first()
        if not user:
            logger.warning("Auth login failed: user not found username=%s", normalized_username)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="当前账号已被停用",
            )

        password_ok = verify_password(password, user.password_hash)
        if not password_ok:
            logger.warning("Auth login failed: password mismatch username=%s", normalized_username)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误",
            )

        storage = ensure_user_space(user)
        user.user_db_path = str(storage.db_path)
        user.storage_root = str(storage.root)
        user.last_login_at = datetime.utcnow()
        db.commit()
        db.refresh(user)

        access_token = create_access_token(user.user_uuid)
        logger.info("Auth login success username=%s user_uuid=%s", normalized_username, user.user_uuid)
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "user": self.serialize_user(user),
        }

    def logout(self) -> dict:
        return {"success": True}

    def serialize_user(self, user: User) -> dict:
        return {
            "id": user.user_uuid,
            "user_uuid": user.user_uuid,
            "username": user.username,
            "role": user.role,
            "created_at": user.created_at,
            "last_login_at": user.last_login_at,
        }


def ensure_user_space(user: User) -> UserStorage:
    if not user.user_uuid:
        user.user_uuid = str(uuid4())

    storage = build_user_storage(
        user.user_uuid,
        storage_root=user.storage_root,
        user_db_path=user.user_db_path,
    )
    ensure_user_storage(storage)
    initialize_user_database(storage.db_path)
    return storage


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_auth_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录后再访问系统",
        )

    payload = decode_access_token(credentials.credentials)
    subject = payload.get("sub")
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录状态已失效，请重新登录",
        )

    user = db.query(User).filter(User.user_uuid == str(subject)).first()
    if not user:
        try:
            user_id = int(subject)
        except (TypeError, ValueError):
            user_id = None
        if user_id is not None:
            user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="当前账号不存在，请重新登录",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="当前账号已被停用",
        )

    return user


def get_current_user_storage(user: User = Depends(get_current_user)) -> UserStorage:
    return ensure_user_space(user)


def get_current_business_db(storage: UserStorage = Depends(get_current_user_storage)):
    maker = get_user_sessionmaker(storage.db_path)
    db = maker()
    try:
        yield db
    finally:
        db.close()
