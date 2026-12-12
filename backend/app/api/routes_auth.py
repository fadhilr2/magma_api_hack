"""Console login (B4): POST /api/auth/login, POST /api/auth/logout, GET /api/auth/me.

With DEMO_LOGIN=true, also GET /api/auth/demo and POST /api/auth/demo-login
(one click per role, for demos; 404 when off).
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.auth.deps import SESSION_COOKIE, current_user, require_xrw
from app.auth.service import AuthError, CurrentUser, LoginRateLimited

router = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(require_xrw)])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class DemoLoginRequest(BaseModel):
    role: Literal["operator", "coordinator"]


def _set_session(response: Response, auth, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(auth.ttl.total_seconds()),
        path="/",
        httponly=True,
        secure=auth.settings.session_cookie_secure,
        samesite="lax",
    )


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
    _set_session(response, auth, token)
    return user.out()


@router.get("/demo")
def demo(request: Request) -> dict:
    """Whether the login page shows the one-click demo buttons."""
    return {"enabled": request.app.state.settings.demo_login}


@router.post("/demo-login")
def demo_login(request: Request, body: DemoLoginRequest, response: Response) -> dict:
    """Log in as the seeded account of a role; ends the caller's current session (role switch)."""
    auth = request.app.state.auth
    if not auth.settings.demo_login:
        raise HTTPException(404, "Not Found")
    try:
        user, token = auth.demo_login(body.role)
    except AuthError as exc:
        raise HTTPException(409, str(exc)) from None
    auth.logout(request.cookies.get(SESSION_COOKIE))
    _set_session(response, auth, token)
    return user.out()


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    request.app.state.auth.logout(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True,
                           secure=request.app.state.auth.settings.session_cookie_secure, samesite="lax")


@router.get("/me")
def me(user: Annotated[CurrentUser, Depends(current_user)]) -> dict:
    return user.out()
