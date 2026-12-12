from abc import ABC, abstractmethod

from backend.src.domain.user import User


class UserRepositoryABC(ABC):
    @abstractmethod
    def add(self, user: User) -> None: ...
