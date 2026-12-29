from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import sqlite3

from app.core.dependencies import get_current_user, get_db
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["인증"])


class SignupRequest(BaseModel):
    username: str
    password: str
    nickname: str


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    user_id: int
    nickname: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(
    request: SignupRequest, connection: sqlite3.Connection = Depends(get_db)
):
    username = request.username.strip()
    nickname = request.nickname.strip()
    if not username or not request.password or not nickname:
        raise HTTPException(status_code=422, detail="아이디, 비밀번호, 닉네임은 비울 수 없습니다")

    try:
        return auth_service.create_fan(
            connection, username, request.password, nickname
        )
    except auth_service.DuplicateUsernameError as error:
        raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다") from error


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, connection: sqlite3.Connection = Depends(get_db)):
    token = auth_service.login(connection, request.username.strip(), request.password)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 틀렸습니다",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token


@router.get("/me", response_model=UserResponse)
def read_me(user: dict = Depends(get_current_user)):
    return user
