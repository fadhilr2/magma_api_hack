"""Console login (B4): POST /api/auth/login, POST /api/auth/logout, GET /api/auth/me."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.auth.deps import SESSION_COOKIE, current_user, require_xrw
from app.auth.service import AuthError, CurrentUser, LoginRateLimited

router = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(require_xrw)])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(request: Request, body: LoginRequest, response: Response) -> dict:
    auth = request.app.state.auth
    ip = request.client.host if request.client else "unknown"
    try:
        user, token = auth.login(body.username, body.password, ip)
    except LoginRateLimited as exc:
        return JSONResponse(status_code=429, content={"detail": str(exc)},
                            headers={"Retry-After": str(exc.retry_after_s)})
    except AuthError as exc:
        raise HTTPException(401, str(exc)) from None
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(auth.ttl.total_seconds()),
        path="/",
        httponly=True,
        secure=auth.settings.session_cookie_secure,
        samesite="lax",
    )
    return user.out()


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    request.app.state.auth.logout(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True,
                           secure=request.app.state.auth.settings.session_cookie_secure, samesite="lax")


@router.get("/me")
def me(user: Annotated[CurrentUser, Depends(current_user)]) -> dict:
    return user.out()
