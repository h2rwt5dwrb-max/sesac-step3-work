"""FastAPI 요청 함수. 화면은 이 모듈을 통해서만 서버와 통신합니다."""

import os
from typing import Any

import httpx

API_URL = os.environ.get("IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")
DEFAULT_TIMEOUT = 15.0
CHAT_TIMEOUT = 180.0


class ApiError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def request(method: str, path: str, *, token: str | None = None,
            params: dict[str, Any] | None = None, body: dict[str, Any] | None = None,
            timeout: float = DEFAULT_TIMEOUT) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else None
    try:
        response = httpx.request(
            method, f"{API_URL}{path}", headers=headers, params=params,
            json=body, timeout=timeout,
        )
    except httpx.RequestError as exc:
        raise ApiError(0, "API 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해 주세요.") from exc

    if not response.is_success:
        try:
            detail = response.json().get("detail", "요청을 처리하지 못했습니다.")
        except (ValueError, AttributeError):
            detail = "요청을 처리하지 못했습니다."
        if isinstance(detail, list):
            detail = "입력 내용을 확인해 주세요."
        raise ApiError(response.status_code, str(detail))
    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def signup(username: str, password: str, nickname: str) -> dict:
    return request("POST", "/auth/signup", body={
        "username": username, "password": password, "nickname": nickname,
    })


def login(username: str, password: str) -> dict:
    return request("POST", "/auth/login", body={"username": username, "password": password})


def me(token: str) -> dict:
    return request("GET", "/auth/me", token=token)


def idols() -> list[dict]:
    return request("GET", "/idols")


def idol(idol_number: int) -> dict:
    return request("GET", f"/idols/{idol_number}")


def schedules(*, idol_number: int | None = None) -> list[dict]:
    params = {"idol_number": idol_number} if idol_number is not None else None
    return request("GET", "/schedules", params=params)


def send_message(token: str, idol_number: int, content: str) -> dict:
    return request(
        "POST", f"/idols/{idol_number}/messages", token=token,
        body={"content": content}, timeout=CHAT_TIMEOUT,
    )


def history(token: str, idol_number: int) -> list[dict]:
    return request("GET", f"/idols/{idol_number}/messages", token=token)


def memories(token: str) -> list[dict]:
    return request("GET", "/memories", token=token)


def delete_memory(token: str, memory_id: int) -> dict:
    return request("DELETE", f"/memories/{memory_id}", token=token)


def create_schedule(token: str, idol_number: int, title: str, starts_at: str) -> dict:
    return request("POST", "/admin/schedules", token=token, body={
        "idol_number": idol_number, "title": title, "starts_at": starts_at,
    })


def asset_url(path: str | None) -> str | None:
    if not path:
        return None
    return path if path.startswith(("http://", "https://")) else f"{API_URL}/{path.lstrip('/')}"
