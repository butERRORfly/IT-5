from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.src.application.ports.user_session_repository import UserSessionRepositoryABC
from backend.src.domain.user_session import ActiveUserSession, UserSession
from backend.src.infrastructure.database.models.user_sessions import (
    UserSession as UserSessionModel,
)


class PostgresUserSessionRepositoryABC(UserSessionRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user_session: UserSession) -> None:
        self._session.add(
            UserSessionModel(
                id=user_session.id,
                user_id=user_session.user_id,
                session_token_hash=user_session.session_token_hash,
                created_at=user_session.created_at,
                expires_at=user_session.expires_at,
                revoked_at=user_session.revoked_at,
            )
        )

    def get_active_session(self, token_hash: bytes, now: datetime) -> ActiveUserSession | None:
        statement = select(UserSessionModel.id, UserSessionModel.user_id, UserSessionModel.expires_at).where(
            UserSessionModel.session_token_hash == token_hash,
            UserSessionModel.expires_at > now,
            UserSessionModel.revoked_at.is_(None),
        )
        row = self._session.execute(statement).tuples().one_or_none()
        return ActiveUserSession(*row) if row is not None else None

    def revoke(self, session_id: UUID, revoked_at: datetime) -> None:
        statement = (
            update(UserSessionModel)
            .where(
                UserSessionModel.id == session_id,
                UserSessionModel.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )
        self._session.execute(statement)
