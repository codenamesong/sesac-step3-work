from datetime import datetime
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.dependencies import get_current_user, get_db
from app.services import community_service, idol_service, schedule_service

router = APIRouter(prefix="/idols", tags=["아이돌·일정"])


class IdolSummary(BaseModel):
    idol_id: int
    name: str
    image_url: str


class IdolListResponse(BaseModel):
    idols: list[IdolSummary]


class IdolDetailResponse(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str


class ScheduleResponse(BaseModel):
    schedule_id: int
    idol_id: int
    title: str
    kind: str
    starts_at: str


class ScheduleListResponse(BaseModel):
    schedules: list[ScheduleResponse]


class IdolCommentSummary(BaseModel):
    comment_id: int
    content: str
    photo_url: str | None


class PostSummary(BaseModel):
    post_id: int
    idol_id: int
    author_user_id: int
    author_nickname: str
    content: str
    created_at: str
    idol_comment: IdolCommentSummary | None


class PostListResponse(BaseModel):
    posts: list[PostSummary]


@router.get("", response_model=IdolListResponse)
def read_idols(connection: sqlite3.Connection = Depends(get_db)):
    return {"idols": idol_service.list_idols(connection)}


@router.get("/{idol_id}", response_model=IdolDetailResponse)
def read_idol(idol_id: int, connection: sqlite3.Connection = Depends(get_db)):
    idol = idol_service.get_idol(connection, idol_id)
    if idol is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다")
    return idol


@router.get("/{idol_id}/schedules", response_model=ScheduleListResponse)
def read_schedules(
    idol_id: int,
    month: str | None = None,
    connection: sqlite3.Connection = Depends(get_db),
):
    if idol_service.get_idol(connection, idol_id) is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다")

    if month is not None:
        try:
            parsed_month = datetime.strptime(month, "%Y-%m")
        except ValueError as error:
            raise HTTPException(
                status_code=422, detail="month는 YYYY-MM 형식이어야 합니다"
            ) from error
        if parsed_month.strftime("%Y-%m") != month:
            raise HTTPException(status_code=422, detail="month는 YYYY-MM 형식이어야 합니다")

    return {"schedules": schedule_service.list_schedules(connection, idol_id, month)}


@router.get("/{idol_id}/posts", response_model=PostListResponse)
def read_posts(
    idol_id: int,
    _user: dict = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        return {"posts": community_service.list_posts(connection, idol_id)}
    except community_service.IdolNotFoundError as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다") from error
