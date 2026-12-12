from abc import ABC, abstractmethod

from backend.src.domain.user_session import UserSession


class UserSessionRepositoryABC(ABC):
    @abstractmethod
    def add(self, user_session: UserSession) -> None: ...
