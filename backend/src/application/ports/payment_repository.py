from abc import ABC, abstractmethod
from uuid import UUID

from backend.src.domain.payment import Payment, PaymentStatus


class PaymentRepositoryABC(ABC):
    @abstractmethod
    def add(self, payment: Payment) -> None: ...

    @abstractmethod
    def get_by_id(
            self, payment_id: UUID, *, rental_id: UUID | None = None, for_update: bool = False,
    ) -> Payment | None: ...

    @abstractmethod
    def get_latest_by_status(
            self, rental_id: UUID, status: PaymentStatus, *, for_update: bool = False,
    ) -> Payment | None: ...

    @abstractmethod
    def list_for_rental(self, rental_id: UUID) -> list[Payment]: ...

    @abstractmethod
    def save_result(self, payment: Payment) -> None: ...

    @abstractmethod
    def attach_receipt(self, payment_id: UUID, file_key: str) -> None: ...
