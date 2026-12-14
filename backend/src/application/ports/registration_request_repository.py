from abc import ABC, abstractmethod
from uuid import UUID

from backend.src.domain.registration_request import RegistrationRequest


class RegistrationRequestRepositoryABC(ABC):
    @abstractmethod
    def add(self, registration_request: RegistrationRequest) -> None: ...

    @abstractmethod
    def has_pending(self, user_id: UUID) -> bool: ...

    @abstractmethod
    def exists(self, request_id: UUID) -> bool: ...
