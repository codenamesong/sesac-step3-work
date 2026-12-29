from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import sqlite3

from app.core.dependencies import get_db, require_manager
from app.services import schedule_service

router = APIRouter(
    prefix="/manager",
    tags=["매니저"],
    dependencies=[Depends(require_manager)],
)


class ScheduleCreateRequest(BaseModel):
    idol_id: int
    title: str
    kind: str
    starts_at: str


class ScheduleResponse(BaseModel):
    schedule_id: int
    idol_id: int
    title: str
    kind: str
    starts_at: str


@router.post(
    "/schedules",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule(
    request: ScheduleCreateRequest,
    connection: sqlite3.Connection = Depends(get_db),
):
    if not request.title.strip() or not request.kind.strip():
        raise HTTPException(status_code=422, detail="제목과 종류는 비울 수 없습니다")

    try:
        return schedule_service.create_schedule(
            connection,
            request.idol_id,
            request.title.strip(),
            request.kind.strip(),
            request.starts_at,
        )
    except schedule_service.IdolNotFoundError as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다") from error
    except schedule_service.InvalidScheduleTimeError as error:
        raise HTTPException(
            status_code=422, detail="starts_at은 YYYY-MM-DDTHH:MM 형식이어야 합니다"
        ) from error
    except schedule_service.DuplicateScheduleTimeError as error:
        raise HTTPException(
            status_code=409, detail="같은 아이돌의 같은 시각에 일정이 있습니다"
        ) from error
