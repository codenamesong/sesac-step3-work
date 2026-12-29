from collections.abc import Iterator
import sqlite3

from fastapi import Depends, Header, HTTPException

from app.db.connection import connect_db
from app.db import sessions as session_db
from app.db import users as user_db
from app.core.security import current_utc_timestamp, hash_access_token


def get_db() -> Iterator[sqlite3.Connection]:
    connection = connect_db()
    try:
        yield connection
    finally:
        connection.close()


def get_current_user(
    authorization: str | None = Header(default=None),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요합니다",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.removeprefix("Bearer ").strip()
    session = session_db.get_active_session(
        connection, hash_access_token(token), current_utc_timestamp()
    )
    if session is None:
        raise HTTPException(
            status_code=401,
            detail="토큰이 없거나 틀리거나 만료되었습니다",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = user_db.get_user_by_id(connection, session["user_id"])
    if user is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다")
    return dict(user)


def require_manager(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "manager":
        raise HTTPException(status_code=403, detail="매니저 권한이 필요합니다")
    return user


def require_fan(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "fan":
        raise HTTPException(status_code=403, detail="팬 권한이 필요합니다")
    return user
