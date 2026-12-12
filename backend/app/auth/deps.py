"""FastAPI dependencies for console routes (docs/backend_architecture.md §13).

- ``current_user``: a valid session cookie, otherwise 401.
- ``require_role(...)``: one of the given roles, otherwise 403.
- ``require_xrw``: state-changing calls must carry ``X-Requested-With`` (CSRF
  protection: a cross-site form can't set it, and a cross-site fetch that sets
  it needs CORS, which the app doesn't allow).
"""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from app.auth.service import CurrentUser

SESSION_COOKIE = "session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def require_xrw(
    request: Request,
    x_requested_with: Annotated[
        str | None,
        Header(description="Required on POST/PUT/PATCH/DELETE, any value, e.g. XMLHttpRequest"),
    ] = None,
) -> None:
    if request.method not in SAFE_METHODS and not (x_requested_with or "").strip():
        raise HTTPException(403, "Missing X-Requested-With header")


def current_user(request: Request) -> CurrentUser:
    user = request.app.state.auth.user_for_token(request.cookies.get(SESSION_COOKIE))
    if user is None:
        raise HTTPException(401, "Not logged in")
    request.state.user = user
    return user


def require_role(*roles: str):
    def _check(user: Annotated[CurrentUser, Depends(current_user)]) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(403, f"Needs role: {' or '.join(roles)}")
        return user

    return _check
