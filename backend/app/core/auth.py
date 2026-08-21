from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import HTTPException, Request, status

from app.core.config import settings

COOKIE_NAME = "jarvis_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 7


def _secret_bytes() -> bytes:
    secret = settings.auth_secret or (
        f"{settings.app_name}:{settings.test_user}:{settings.test_password}:jarvis-session"
    )
    return hashlib.sha256(secret.encode("utf-8")).digest()


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_session_token(username: str) -> str:
    payload = {"u": username, "exp": int(time.time()) + SESSION_TTL_SECONDS}
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(_secret_bytes(), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64encode(signature)}"


def parse_session_token(token: str | None) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    body, _, signature = token.partition(".")
    expected = _b64encode(
        hmac.new(_secret_bytes(), body.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        payload = json.loads(_b64decode(body))
    except (ValueError, json.JSONDecodeError):
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    username = payload.get("u")
    if not isinstance(username, str) or username != settings.test_user:
        return None
    return payload


def credentials_valid(username: str, password: str) -> bool:
    if not settings.test_user or not settings.test_password:
        return False
    user_ok = hmac.compare_digest(
        hashlib.sha256(username.encode("utf-8")).digest(),
        hashlib.sha256(settings.test_user.encode("utf-8")).digest(),
    )
    pass_ok = hmac.compare_digest(
        hashlib.sha256(password.encode("utf-8")).digest(),
        hashlib.sha256(settings.test_password.encode("utf-8")).digest(),
    )
    return user_ok and pass_ok


def cookie_secure(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    return proto == "https"


def session_cookie_kwargs(request: Request, token: str | None = None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "key": COOKIE_NAME,
        "max_age": SESSION_TTL_SECONDS,
        "httponly": True,
        "samesite": "lax",
        "secure": cookie_secure(request),
        "path": settings.cookie_path,
    }
    if token is not None:
        kwargs["value"] = token
    return kwargs


def extract_token(request: Request) -> str | None:
    authorization = request.headers.get("authorization")
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return request.cookies.get(COOKIE_NAME)


async def require_user(request: Request) -> str:
    payload = parse_session_token(extract_token(request))
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return str(payload["u"])
