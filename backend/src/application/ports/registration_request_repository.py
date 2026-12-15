from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from backend.src.domain.registration_request import (
    RegistrationDocument,
    RegistrationRequest,
    RegistrationRequestState,
    RegistrationRequestStatus,
)


class RegistrationRequestRepositoryABC(ABC):
    @abstractmethod
    def add(self, registration_request: RegistrationRequest) -> None: ...

    @abstractmethod
    def has_pending(self, user_id: UUID) -> bool: ...

    @abstractmethod
    def has_documents_from_another_user(
            self, user_id: UUID, passport_number: str, driver_license: str, *, lock: bool = False,
    ) -> bool: ...

    @abstractmethod
    def exists(self, request_id: UUID) -> bool: ...

    @abstractmethod
    def list_by_status(
            self, status: RegistrationRequestStatus, limit: int, offset: int,
    ) -> list[RegistrationRequestState]: ...

    @abstractmethod
    def get(self, request_id: UUID) -> RegistrationRequest | None: ...

    @abstractmethod
    def get_owned(self, request_id: UUID, user_id: UUID) -> RegistrationRequest | None: ...

    @abstractmethod
    def list_owned(self, user_id: UUID, limit: int, offset: int) -> list[RegistrationRequestState]: ...

    @abstractmethod
    def count_owned(self, user_id: UUID) -> int: ...

    @abstractmethod
    def get_state(self, request_id: UUID) -> RegistrationRequestState | None: ...

    @abstractmethod
    def latest_for_user(self, user_id: UUID) -> RegistrationRequestState | None: ...

    @abstractmethod
    def list_owned_documents(self, request_id: UUID, user_id: UUID) -> list[RegistrationDocument]: ...

    @abstractmethod
    def get_document(
            self, request_id: UUID, document_id: UUID, *, owner_user_id: UUID | None = None,
    ) -> RegistrationDocument | None: ...

    @abstractmethod
    def review_pending(
            self,
            request_id: UUID,
            status: RegistrationRequestStatus,
            reviewer_id: UUID,
            reviewed_at: datetime,
            reason: str | None,
    ) -> bool: ...
