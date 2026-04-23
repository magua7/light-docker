from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.storage import UserStorage
from app.services.auth_service import get_current_business_db, get_current_user_storage
from app.services.task_service import TaskService
from app.utils.coordinates import parse_coordinate_text
from app.utils.response import success_response


router = APIRouter(prefix="/tasks", tags=["检测任务"])
task_service = TaskService()


@router.post("/create")
def create_task(
    longitude: str = Form(...),
    latitude: str = Form(...),
    location_name: str | None = Form(default=None),
    remark: str | None = Form(default=None),
    images: list[UploadFile] | None = File(default=None),
    east_image: UploadFile | None = File(default=None),
    south_image: UploadFile | None = File(default=None),
    west_image: UploadFile | None = File(default=None),
    north_image: UploadFile | None = File(default=None),
    db: Session = Depends(get_current_business_db),
    storage: UserStorage = Depends(get_current_user_storage),
):
    try:
        normalized_longitude = parse_coordinate_text(
            longitude,
            field_label="经度",
            min_value=-180,
            max_value=180,
        )
        normalized_latitude = parse_coordinate_text(
            latitude,
            field_label="纬度",
            min_value=-90,
            max_value=90,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    data = task_service.create_task(
        db,
        longitude=normalized_longitude,
        latitude=normalized_latitude,
        location_name=location_name,
        remark=remark,
        upload_dir=storage.uploads_dir,
        images=images,
        east_image=east_image,
        south_image=south_image,
        west_image=west_image,
        north_image=north_image,
    )
    return success_response(data)


@router.get("/list")
def list_tasks(
    page: int = 1,
    page_size: int = 10,
    keyword: str | None = None,
    level: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    db: Session = Depends(get_current_business_db),
):
    data = task_service.list_tasks(
        db,
        page=page,
        page_size=page_size,
        keyword=keyword,
        level=level,
        start_time=start_time,
        end_time=end_time,
    )
    return success_response(data)


@router.get("/{task_id}")
def get_task_detail(task_id: int, db: Session = Depends(get_current_business_db)):
    return success_response(task_service.get_task_detail(db, task_id))


@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_current_business_db),
    storage: UserStorage = Depends(get_current_user_storage),
):
    data = task_service.delete_task(db, task_id, upload_dir=storage.uploads_dir)
    return success_response(data, message="任务已删除")
