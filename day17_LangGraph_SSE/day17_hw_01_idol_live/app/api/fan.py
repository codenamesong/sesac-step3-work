from collections.abc import AsyncIterable

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel
import sqlite3

from app.agents.idol_agent import get_idol_agent
from app.agents.idol_graph import get_reply_graph
from app.core.dependencies import get_db, require_fan
from app.services import community_service, memory_service

router = APIRouter(prefix="/fan", tags=["팬 커뮤니티"])


class PostCreateRequest(BaseModel):
    content: str


class IdolCommentResponse(BaseModel):
    comment_id: int
    content: str
    photo_url: str | None


class PostCreateResponse(BaseModel):
    post_id: int
    idol_id: int
    author_nickname: str
    content: str
    idol_comment: IdolCommentResponse
    idol_comment_count: int


@router.post(
    "/idols/{idol_id}/posts", response_model=PostCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_post(
    idol_id: int, request: PostCreateRequest,
    user: dict = Depends(require_fan),
    connection: sqlite3.Connection = Depends(get_db),
    agent=Depends(get_idol_agent, scope="lifespan"),
):
    content = request.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="게시글을 비울 수 없습니다")
    try:
        return community_service.create_post(connection, idol_id, user, content, agent)
    except community_service.IdolNotFoundError as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다") from error


def check_stream_request(
    idol_id: int, request: PostCreateRequest,
    connection: sqlite3.Connection = Depends(get_db),
) -> str:
    """이벤트를 보내기 시작하면 상태 코드를 바꿀 수 없어서 먼저 확인합니다."""
    content = request.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="게시글을 비울 수 없습니다")
    try:
        community_service.ensure_idol(connection, idol_id)
    except community_service.IdolNotFoundError as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다") from error
    return content


@router.post("/idols/{idol_id}/posts/stream", response_class=EventSourceResponse)
async def stream_post(
    idol_id: int,
    user: dict = Depends(require_fan),
    content: str = Depends(check_stream_request),
    connection: sqlite3.Connection = Depends(get_db),
    graph=Depends(get_reply_graph, scope="lifespan"),
) -> AsyncIterable[ServerSentEvent]:
    async for event, data in community_service.stream_post(
        connection, idol_id, user, content, graph,
    ):
        yield ServerSentEvent(event=event, data=data)


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int,
    user: dict = Depends(require_fan),
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        community_service.delete_post(connection, post_id, user["user_id"])
    except community_service.PostNotFoundError as error:
        raise HTTPException(status_code=404, detail="게시글을 찾을 수 없습니다") from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


class MemoryResponse(BaseModel):
    memory_id: int
    content: str
    created_at: str


class MemoryListResponse(BaseModel):
    memories: list[MemoryResponse]


@router.get("/idols/{idol_id}/memories", response_model=MemoryListResponse)
def read_memories(
    idol_id: int,
    user: dict = Depends(require_fan),
    connection: sqlite3.Connection = Depends(get_db),
):
    return {
        "memories": memory_service.list_memories(connection, user["user_id"], idol_id)
    }


@router.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: int,
    user: dict = Depends(require_fan),
    connection: sqlite3.Connection = Depends(get_db),
):
    deleted = memory_service.delete_memory(connection, memory_id, user["user_id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
