from abc import ABC, abstractmethod
from uuid import UUID

from backend.src.domain.user import User


class UserRepositoryABC(ABC):
    @abstractmethod
    def add(self, user: User) -> None: ...

    @abstractmethod
    def get_by_login(self, login: str) -> User | None: ...

    @abstractmethod
    def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    def get_role_codes(self, user_id: UUID) -> tuple[str, ...]: ...

    @abstractmethod
    def assign_client_role(self, user_id: UUID) -> None: ...
