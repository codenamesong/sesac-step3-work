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


def media_url(path: str | None) -> str | None:
    return f"{API_BASE_URL}{path}" if path else None
