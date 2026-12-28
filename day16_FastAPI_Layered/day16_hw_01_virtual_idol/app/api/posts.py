import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.agents.idol_agent import get_idol_agent
from app.core.dependencies import get_current_user, get_db, require_fan
from app.services import community_service

router = APIRouter(prefix="/posts", tags=["게시글·댓글"])


class FanListedComment(BaseModel):
    comment_id: int
    author_type: Literal["fan"]
    author_name: str
    content: str
    parent_comment_id: int | None


class IdolListedComment(FanListedComment):
    author_type: Literal["idol"]
    photo_url: str | None


class CommentListResponse(BaseModel):
    comments: list[FanListedComment | IdolListedComment]


class CommentCreateRequest(BaseModel):
    content: str
    parent_comment_id: int | None = None


class FanCommentResponse(BaseModel):
    comment_id: int
    post_id: int
    author_type: str
    author_name: str
    content: str
    parent_comment_id: int | None


class CommentCreateResponse(BaseModel):
    comment: FanCommentResponse
    idol_reply: IdolListedComment | None
    idol_comment_count: int


@router.get("/{post_id}/comments", response_model=CommentListResponse)
def read_comments(
    post_id: int,
    _user: dict = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        return {"comments": community_service.list_comments(connection, post_id)}
    except community_service.PostNotFoundError as error:
        raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다") from error


@router.post(
    "/{post_id}/comments", response_model=CommentCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: int, request: CommentCreateRequest,
    user: dict = Depends(require_fan),
    connection: sqlite3.Connection = Depends(get_db),
    agent=Depends(get_idol_agent, scope="lifespan"),
):
    content = request.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="댓글을 비울 수 없습니다")
    try:
        return community_service.create_comment(
            connection, post_id, user, content, request.parent_comment_id, agent,
        )
    except community_service.PostNotFoundError as error:
        raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다") from error
    except community_service.ParentCommentNotFoundError as error:
        raise HTTPException(status_code=404, detail="부모 댓글을 찾을 수 없습니다") from error
