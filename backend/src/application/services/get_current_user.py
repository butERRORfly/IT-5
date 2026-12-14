from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.user import User, UserStatus
from backend.src.domain.user_session import hash_session_token


class GetCurrentUser:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def execute(self, token: str | None) -> User | None:
        current = self.execute_with_session(token)
        return current[0] if current else None

    def execute_with_session(self, token: str | None) -> tuple[User, UUID] | None:
        if not token:
            return None

        with self._uow as uow:
            session_ids = uow.sessions.get_active_session_ids(
                token_hash=hash_session_token(token),
                now=datetime.now(UTC),
            )
            if session_ids is None:
                return None
            session_id, user_id = session_ids
            user = uow.users.get_by_id(user_id)

        if user is None or user.status is not UserStatus.ACTIVE:
            return None
        return user, session_id
