from datetime import UTC, datetime

from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.user import User, UserStatus
from backend.src.domain.user_session import hash_session_token


class GetCurrentUser:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def execute(self, token: str | None) -> User | None:
        if not token:
            return None

        with self._uow as uow:
            user_id = uow.sessions.get_active_user_id(
                token_hash=hash_session_token(token),
                now=datetime.now(UTC),
            )
            if user_id is None:
                return None
            user = uow.users.get_by_id(user_id)

        if user is None or user.status is not UserStatus.ACTIVE:
            return None
        return user
