from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..core.security import new_token, token_hash, verify_password
from ..models import AuditLog, AuthSession, User


SESSION_SECONDS = 3600


def login(session: Session, username: str, password: str) -> tuple[str, User] | None:
    user = session.scalar(select(User).where(User.username == username))
    if not verify_password(
        password, user.password_hash if user and user.is_active else None
    ):
        return None
    assert user is not None
    now = datetime.now(timezone.utc)
    token = new_token()
    session.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=token_hash(token),
            expires_at=now + timedelta(seconds=SESSION_SECONDS),
        )
    )
    session.add(
        AuditLog(
            actor_user_id=user.id,
            action="login",
            entity_type="user",
            entity_key=str(user.id),
        )
    )
    session.commit()
    return token, user


def active_session(session: Session, token: str) -> tuple[AuthSession, User] | None:
    return session.execute(
        select(AuthSession, User)
        .join(User, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == token_hash(token),
            AuthSession.expires_at > datetime.now(timezone.utc),
            User.is_active.is_(True),
        )
    ).one_or_none()


def logout(session: Session, current: AuthSession, user: User) -> None:
    session.delete(current)
    session.add(
        AuditLog(
            actor_user_id=user.id,
            action="logout",
            entity_type="user",
            entity_key=str(user.id),
        )
    )
    session.commit()
