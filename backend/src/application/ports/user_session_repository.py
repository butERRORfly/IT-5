from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from backend.src.domain.user_session import UserSession


class UserSessionRepositoryABC(ABC):
    @abstractmethod
    def add(self, user_session: UserSession) -> None: ...

    @abstractmethod
    def get_active_user_id(self, token_hash: bytes, now: datetime) -> UUID | None: ...
