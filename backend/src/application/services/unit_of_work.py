from abc import ABC, abstractmethod

from backend.src.application.ports.user_repository import UserRepositoryABC
from backend.src.application.ports.user_session_repository import UserSessionRepositoryABC


class UnitOfWorkABC(ABC):
    users: UserRepositoryABC
    sessions: UserSessionRepositoryABC

    def __enter__(self) -> "UnitOfWorkABC":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.rollback()

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
