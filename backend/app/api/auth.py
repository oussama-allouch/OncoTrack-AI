import re
from collections import deque
from dataclasses import dataclass
from logging import getLogger
from threading import Lock
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import Field
from sqlalchemy.orm import Session

from ..core.security import PASSWORD_MAX_LENGTH
from ..data import auth as accounts
from ..data.session import get_session
from ..extraction.llm_schema import StrictModel
from ..models import AuthSession, User


router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)
Db = Annotated[Session, Depends(get_session)]
logger = getLogger(__name__)


class Credentials(StrictModel):
    username: Annotated[
        str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    ]
    password: Annotated[
        str,
        Field(
            min_length=1,
            max_length=PASSWORD_MAX_LENGTH,
            repr=False,
            json_schema_extra={"format": "password", "writeOnly": True},
        ),
    ]


class UserView(StrictModel):
    id: int
    username: str
    role: Literal["admin", "reviewer"]


class LoginResult(StrictModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserView


@dataclass
class Principal:
    auth_session: AuthSession
    user: User


class LoginThrottle:
    """Bound password checks across the local API process, independent of username."""

    def __init__(self, maximum: int = 20, window: int = 60):
        self.maximum = maximum
        self.window = window
        self.attempts = deque()
        self.lock = Lock()

    def allow(self) -> bool:
        with self.lock:
            now = monotonic()
            while self.attempts and self.attempts[0] <= now - self.window:
                self.attempts.popleft()
            if len(self.attempts) >= self.maximum:
                return False
            self.attempts.append(now)
            return True


def unauthorized() -> HTTPException:
    return HTTPException(
        401, "Invalid credentials or session", headers={"WWW-Authenticate": "Bearer"}
    )


def current_user(
    db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> Principal:
    if credentials is None or not re.fullmatch(
        r"[A-Za-z0-9_-]{43}", credentials.credentials
    ):
        raise unauthorized()
    result = accounts.active_session(db, credentials.credentials)
    if result is None:
        raise unauthorized()
    return Principal(*result)


Authenticated = Annotated[Principal, Depends(current_user)]


def require_admin(principal: Authenticated) -> Principal:
    if principal.user.role != "admin":
        raise HTTPException(403, "Administrator role required")
    return principal


Admin = Annotated[Principal, Depends(require_admin)]


def user_view(user: User) -> UserView:
    return UserView(id=user.id, username=user.username, role=user.role)


@router.post("/login", response_model=LoginResult)
def login(data: Credentials, request: Request, db: Db) -> LoginResult:
    if not request.app.state.login_throttle.allow():
        raise HTTPException(
            429, "Too many login attempts", headers={"Retry-After": "60"}
        )
    result = accounts.login(db, data.username, data.password)
    if result is None:
        logger.warning("Local authentication failed")
        raise unauthorized()
    token, user = result
    return LoginResult(
        access_token=token, expires_in=accounts.SESSION_SECONDS, user=user_view(user)
    )


@router.get("/me", response_model=UserView)
def me(principal: Authenticated) -> UserView:
    return user_view(principal.user)


@router.post("/logout", status_code=204)
def logout(db: Db, principal: Authenticated) -> Response:
    accounts.logout(db, principal.auth_session, principal.user)
    return Response(status_code=204)
