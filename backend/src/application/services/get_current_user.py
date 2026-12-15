from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.services.client_access import find_rental_client_id
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.user import User, UserStatus
from backend.src.domain.user_session import ActiveUserSession, hash_session_token


@dataclass(frozen=True)
class CurrentUserContext:
    user: User
    session_id: UUID
    expires_at: datetime
    roles: tuple[str, ...]
    client_id: UUID | None

    @property
    def can_rent(self) -> bool:
        return self.client_id is not None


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
            current = self._get_active_user(uow, token)
            if current is None:
                return None
            user, session = current
            return user, session.id

    def execute_with_context(self, token: str | None) -> CurrentUserContext | None:
        if not token:
            return None

        with self._uow as uow:
            current = self._get_active_user(uow, token)
            if current is None:
                return None
            user, session = current
            roles = uow.users.get_role_codes(user.id)
            return CurrentUserContext(
                user=user,
                session_id=session.id,
                expires_at=session.expires_at,
                roles=roles,
                client_id=find_rental_client_id(uow, user.id, roles),
            )

    @staticmethod
    def _get_active_user(uow: UnitOfWorkABC, token: str) -> tuple[User, ActiveUserSession] | None:
        session = uow.sessions.get_active_session(hash_session_token(token), datetime.now(UTC))
        if session is None:
            return None
        user = uow.users.get_by_id(session.user_id)
        if user is None or user.status is not UserStatus.ACTIVE:
            return None
        return user, session
