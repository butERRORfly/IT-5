from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from backend.src.domain.user_session import ActiveUserSession, UserSession


class UserSessionRepositoryABC(ABC):
    @abstractmethod
    def add(self, user_session: UserSession) -> None: ...

    def get_active_user_id(self, token_hash: bytes, now: datetime) -> UUID | None:
        session_ids = self.get_active_session_ids(token_hash, now)
        return session_ids[1] if session_ids else None

    def get_active_session_ids(self, token_hash: bytes, now: datetime) -> tuple[UUID, UUID] | None:
        session = self.get_active_session(token_hash, now)
        return (session.id, session.user_id) if session else None

    @abstractmethod
    def get_active_session(self, token_hash: bytes, now: datetime) -> ActiveUserSession | None: ...

    @abstractmethod
    def revoke(self, session_id: UUID, revoked_at: datetime) -> None: ...
