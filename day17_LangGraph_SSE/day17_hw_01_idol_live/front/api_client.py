import json as jsonlib
import os

import httpx


API_BASE_URL = os.environ.get("VIRTUAL_IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")


class APIError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: dict | None = None,
    params: dict | None = None,
    timeout: float = 15,
) -> dict | None:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        with httpx.Client(base_url=API_BASE_URL, timeout=timeout) as client:
            response = client.request(method, path, headers=headers, json=json, params=params)
            response.raise_for_status()
    except httpx.HTTPStatusError as error:
        detail = error.response.json().get("detail", "요청을 처리하지 못했습니다")
        if isinstance(detail, list):
            detail = "입력한 값을 확인해 주세요"
        raise APIError(str(detail), error.response.status_code) from error
    except httpx.RequestError as error:
        raise APIError("API 서버에 연결할 수 없습니다. 서버가 켜져 있는지 확인해 주세요") from error
    return response.json() if response.content else None


def stream_events(path: str, *, token: str, json: dict, timeout: float = 240):
    """SSE 응답을 끝까지 기다리지 않고 (이벤트 이름, 내용)으로 하나씩 돌려줍니다."""
    headers = {"Authorization": f"Bearer {token}"}
    try:
        with httpx.Client(base_url=API_BASE_URL, timeout=timeout) as client:
            with client.stream("POST", path, headers=headers, json=json) as response:
                if response.is_error:
                    response.read()
                    detail = response.json().get("detail", "요청을 처리하지 못했습니다")
                    raise APIError(str(detail), response.status_code)
                event = None
                for line in response.iter_lines():
                    # ':' 로 시작하는 줄은 연결 유지용이라 건너뜁니다.
                    if line.startswith("event:"):
                        event = line.removeprefix("event:").strip()
                    elif line.startswith("data:"):
                        yield event, jsonlib.loads(line.removeprefix("data:"))
                        if event in ("done", "error"):
                            return
    except httpx.HTTPError as error:
        raise APIError("연결이 끊겼습니다. 게시글 목록을 확인한 뒤 다시 시도해 주세요") from error
    raise APIError("아이돌 댓글을 받지 못했습니다. 잠시 후 다시 시도해 주세요")


def media_url(path: str | None) -> str | None:
    return f"{API_BASE_URL}{path}" if path else None
