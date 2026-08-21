from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.auth import (
    COOKIE_NAME,
    create_session_token,
    credentials_valid,
    require_user,
    session_cookie_kwargs,
)
from app.core.config import settings
from app.schemas.auth import LoginRequest, UserRead

router = APIRouter()


@router.post("/login", response_model=UserRead)
async def login(payload: LoginRequest, request: Request, response: Response) -> UserRead:
    if not settings.test_user or not settings.test_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TEST_USER and TEST_PASSWORD are not configured",
        )
    if not credentials_valid(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_session_token(payload.username)
    response.set_cookie(**session_cookie_kwargs(request, token))
    return UserRead(
        username=payload.username,
        token=token,
        debug=settings.debug,
    )


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict[str, str]:
    kwargs = session_cookie_kwargs(request)
    kwargs.pop("max_age", None)
    response.delete_cookie(
        key=COOKIE_NAME,
        path=kwargs["path"],
        httponly=kwargs["httponly"],
        samesite=kwargs["samesite"],
        secure=kwargs["secure"],
    )
    return {"ok": "true"}


@router.get("/me", response_model=UserRead)
async def me(username: str = Depends(require_user)) -> UserRead:
    return UserRead(username=username, debug=settings.debug)
