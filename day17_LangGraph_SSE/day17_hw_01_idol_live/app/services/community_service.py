import asyncio
from collections.abc import AsyncIterator
import logging
import sqlite3
from datetime import datetime
from threading import Lock
from zoneinfo import ZoneInfo

from app.agents.idol_agent import IdolContext, finish_reply, make_reply
from app.db import comments as comment_db
from app.db import idols as idol_db
from app.db import memories as memory_db
from app.db import posts as post_db

KOREA = ZoneInfo("Asia/Seoul")
ERROR_MESSAGE = "지금은 댓글을 만들 수 없어요. 잠시 후 다시 올려 주세요."
TOOL_MESSAGES = {
    "find_schedule": "일정을 찾고 있습니다",
    "remember_fan": "이야기를 기억하고 있습니다",
    "send_photo": "사진을 그리고 있습니다",
}
_user_locks: dict[int, Lock] = {}
_locks_guard = Lock()


def user_lock(user_id: int) -> Lock:
    with _locks_guard:
        if user_id not in _user_locks:
            _user_locks[user_id] = Lock()
        return _user_locks[user_id]


class IdolNotFoundError(Exception):
    pass


class PostNotFoundError(Exception):
    pass


class ParentCommentNotFoundError(Exception):
    pass


def now_text() -> str:
    return datetime.now(KOREA).strftime("%Y-%m-%dT%H:%M:%S")


def ensure_idol(connection: sqlite3.Connection, idol_id: int) -> None:
    if idol_db.get_idol(connection, idol_id) is None:
        raise IdolNotFoundError


def idol_context(connection: sqlite3.Connection, idol_id: int, user: dict) -> IdolContext:
    idol = idol_db.get_idol(connection, idol_id)
    if idol is None:
        raise IdolNotFoundError
    memories = [row["content"] for row in memory_db.list_memories(
        connection, user["user_id"], idol_id
    )]
    return IdolContext(idol_id, user["user_id"], dict(idol), user["nickname"], memories)


def list_posts(connection: sqlite3.Connection, idol_id: int) -> list[dict]:
    if idol_db.get_idol(connection, idol_id) is None:
        raise IdolNotFoundError
    return [
        {
            "post_id": row["post_id"],
            "idol_id": row["idol_id"],
            "author_user_id": row["author_user_id"],
            "author_nickname": row["author_nickname"],
            "content": row["content"],
            "created_at": row["created_at"],
            "idol_comment": (
                {"comment_id": row["comment_id"], "content": row["idol_content"],
                 "photo_url": row["photo_url"]}
                if row["comment_id"] is not None else None
            ),
        }
        for row in post_db.list_posts(connection, idol_id)
    ]


def delete_post(connection: sqlite3.Connection, post_id: int, user_id: int) -> None:
    post = post_db.get_post(connection, post_id)
    if post is None or post["user_id"] != user_id:
        raise PostNotFoundError
    with connection:
        post_db.delete_post(connection, post_id)


def create_post(
    connection: sqlite3.Connection, idol_id: int, user: dict, content: str, agent,
) -> dict:
    with user_lock(user["user_id"]):
        return _create_post(connection, idol_id, user, content, agent)


def _create_post(
    connection: sqlite3.Connection, idol_id: int, user: dict, content: str, agent,
) -> dict:
    context = idol_context(connection, idol_id, user)
    reply = make_reply(agent, context, content)
    return _save_post(connection, context, user, content, reply)


def _save_post(
    connection: sqlite3.Connection, context: IdolContext, user: dict, content: str, reply: str,
) -> dict:
    if not reply:
        raise RuntimeError("아이돌 답글이 비어 있습니다")
    idol_id = context.idol_id
    created_at = now_text()
    try:
        post_id = post_db.create_post(
            connection, idol_id, user["user_id"], content, created_at
        )
        comment_id = comment_db.create_comment(
            connection, post_id, "idol", None, user["user_id"],
            reply, context.photo_url, None, created_at,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {
        "post_id": post_id, "idol_id": idol_id,
        "author_nickname": user["nickname"], "content": content,
        "idol_comment": {"comment_id": comment_id, "content": reply,
                         "photo_url": context.photo_url},
        "idol_comment_count": 1,
    }


async def stream_post(
    connection: sqlite3.Connection, idol_id: int, user: dict, content: str, graph,
) -> AsyncIterator[tuple[str, dict]]:
    """게시글 작성과 같은 일을 하면서 팬에게 보낼 (이벤트 이름, 내용)을 차례로 돌려줍니다."""
    lock = user_lock(user["user_id"])
    # 스레드 잠금을 그냥 기다리면 이벤트 루프가 멈춰 다른 팬의 요청까지 막힙니다.
    while not lock.acquire(blocking=False):
        await asyncio.sleep(0.1)
    try:
        context = idol_context(connection, idol_id, user)
        reply = ""
        refused = False
        # 에이전트가 그래프 안의 하위 그래프라서 subgraphs=True 여야 글 조각이 나옵니다.
        async for _, mode, data in graph.astream(
            {"messages": [{"role": "user", "content": content}]},
            context=context, stream_mode=["messages", "updates"], subgraphs=True,
        ):
            if mode == "messages":
                chunk, metadata = data
                # 도구가 돌려준 글은 빼고 모델이 쓴 글만 보냅니다.
                if metadata.get("langgraph_node") == "model" and chunk.text:
                    yield "text", {"text": str(chunk.text)}
                continue
            if "refuse" in data:
                reply = data["refuse"]["messages"][-1].text
                refused = True
                yield "text", {"text": str(reply)}
                continue
            for message in (data.get("model") or {}).get("messages", []):
                reply = str(message.text).strip()
                for call in getattr(message, "tool_calls", []):
                    # 모델이 없는 도구 이름을 부르면 안내 없이 넘어갑니다.
                    if call["name"] in TOOL_MESSAGES:
                        yield "status", {"tool": call["name"],
                                         "message": TOOL_MESSAGES[call["name"]]}
        # 정해 둔 거절 말은 사진 실패 안내로 바꾸지 않고 그대로 저장합니다.
        if reply and not refused:
            reply = finish_reply(context, reply, content)
        yield "done", _save_post(connection, context, user, content, str(reply))
    except Exception:
        # 이미 200 을 보낸 뒤라 상태 코드 대신 이벤트로 알립니다. 원인은 로그에만 남깁니다.
        logging.exception("stream_post failed idol_id=%s user_id=%s", idol_id, user["user_id"])
        yield "error", {"message": ERROR_MESSAGE}
    finally:
        lock.release()


def list_comments(connection: sqlite3.Connection, post_id: int) -> list[dict]:
    if post_db.get_post(connection, post_id) is None:
        raise PostNotFoundError
    return [dict(row) for row in comment_db.list_comments(connection, post_id)]


def comment_prompt(post, thread: list[dict], nickname: str, content: str) -> str:
    """지난 대화와 지금 답할 댓글을 나눠 적습니다. 섞어 주면 모델이 게시글의 부탁에 또 답합니다."""
    history = [f"{post['author_nickname']}의 게시글: {post['content']}"]
    history += [f"{comment['author_name']}의 댓글: {comment['content']}" for comment in thread]
    return (
        "<지난 대화> 이미 답한 내용입니다.\n" + "\n".join(history) + "\n</지난 대화>\n\n"
        f"<지금 답할 댓글> {nickname}: {content} </지금 답할 댓글>\n\n"
        "지금 답할 댓글에만 답하세요. 지난 대화의 주제는 지금 댓글이 그 이야기를 "
        "이어 갈 때만 말하고, 새로운 이야기라면 꺼내지 마세요."
    )


def comment_thread(comments: list[dict], parent_comment_id: int | None) -> list[dict]:
    """게시글에 처음 단 아이돌 댓글과, 지금 댓글이 답하는 댓글 줄기를 오래된 순서로 고릅니다."""
    by_id = {comment["comment_id"]: comment for comment in comments}
    chain = []
    while parent_comment_id in by_id:
        chain.append(by_id[parent_comment_id])
        parent_comment_id = by_id[parent_comment_id]["parent_comment_id"]
    first = next((c for c in comments
                  if c["author_type"] == "idol" and c["parent_comment_id"] is None), None)
    if first is not None and first not in chain:
        chain.append(first)
    return chain[::-1]


def create_comment(
    connection: sqlite3.Connection, post_id: int, user: dict,
    content: str, parent_comment_id: int | None, agent,
) -> dict:
    with user_lock(user["user_id"]):
        return _create_comment(connection, post_id, user, content, parent_comment_id, agent)


def _create_comment(
    connection: sqlite3.Connection, post_id: int, user: dict,
    content: str, parent_comment_id: int | None, agent,
) -> dict:
    post = post_db.get_post(connection, post_id)
    if post is None:
        raise PostNotFoundError
    if parent_comment_id is not None:
        parent = comment_db.get_comment(connection, parent_comment_id)
        if parent is None or parent["post_id"] != post_id:
            raise ParentCommentNotFoundError

    count = comment_db.count_idol_comments(connection, post_id)
    context = None
    reply = None
    if count < 5:
        context = idol_context(connection, post["idol_id"], user)
        comments = list_comments(connection, post_id)
        reply = make_reply(
            agent, context,
            comment_prompt(post, comment_thread(comments, parent_comment_id),
                           user["nickname"], content),
            photo_request_text=content,
        )
        if not reply:
            raise RuntimeError("아이돌 답글이 비어 있습니다")

    created_at = now_text()
    try:
        connection.execute("BEGIN IMMEDIATE")
        count = comment_db.count_idol_comments(connection, post_id)
        comment_id = comment_db.create_comment(
            connection, post_id, "fan", user["user_id"], None,
            content, None, parent_comment_id, created_at,
        )
        idol_reply = None
        if count < 5 and reply is not None and context is not None:
            reply_id = comment_db.create_comment(
                connection, post_id, "idol", None, user["user_id"],
                reply, context.photo_url, comment_id, created_at,
            )
            idol_reply = {
                "comment_id": reply_id, "author_type": "idol",
                "author_name": context.idol["name"], "content": reply,
                "photo_url": context.photo_url, "parent_comment_id": comment_id,
            }
            count += 1
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {
        "comment": {
            "comment_id": comment_id, "post_id": post_id,
            "author_type": "fan", "author_name": user["nickname"],
            "content": content, "parent_comment_id": parent_comment_id,
        },
        "idol_reply": idol_reply,
        "idol_comment_count": count,
    }
