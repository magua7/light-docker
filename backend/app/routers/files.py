from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.core.storage import UserStorage
from app.services.auth_service import get_current_user_storage
from app.utils.file import resolve_user_file


router = APIRouter(prefix="/files", tags=["用户文件"])


@router.get("/uploads/{relative_path:path}")
def read_upload_file(
    relative_path: str,
    storage: UserStorage = Depends(get_current_user_storage),
):
    target = resolve_user_file(storage.uploads_dir, relative_path)
    return FileResponse(target)


@router.get("/reports/{relative_path:path}")
def read_report_file(
    relative_path: str,
    storage: UserStorage = Depends(get_current_user_storage),
):
    target = resolve_user_file(storage.reports_dir, relative_path)
    return FileResponse(target)
