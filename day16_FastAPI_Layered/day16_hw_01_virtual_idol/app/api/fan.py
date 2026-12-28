from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
import sqlite3

from app.core.dependencies import get_current_user, get_db
from app.services import memory_service

router = APIRouter(prefix="/fan", tags=["팬 커뮤니티"])


class MemoryResponse(BaseModel):
    memory_id: int
    content: str
    created_at: str


class MemoryListResponse(BaseModel):
    memories: list[MemoryResponse]


@router.get("/idols/{idol_id}/memories", response_model=MemoryListResponse)
def read_memories(
    idol_id: int,
    user: dict = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    return {
        "memories": memory_service.list_memories(connection, user["user_id"], idol_id)
    }


@router.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: int,
    user: dict = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    deleted = memory_service.delete_memory(connection, memory_id, user["user_id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
