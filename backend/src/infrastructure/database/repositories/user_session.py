from sqlalchemy.orm import Session

from backend.src.application.ports.user_session_repository import UserSessionRepositoryABC
from backend.src.domain.user_session import UserSession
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
