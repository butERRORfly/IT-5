from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime

from src.modules.rental_operations.application.payment_records import RentalPayments


@dataclass(frozen=True)
class LockedRental:
    rental_id: int
    car_id: int
    car_status: str
    rental_status: str
    actual_return_at: datetime | None
    inspection_stages: frozenset[str]


class RentalRecords(ABC):
    @abstractmethod
    def lock_for_operation(self, rental_id: int) -> LockedRental | None:
        """Lock the car, then its rental; read recorded stages in this transaction."""


@dataclass(frozen=True)
class RentalOperation:
    rental: LockedRental | None
    payments: RentalPayments


class RentalOperationUnitOfWork(ABC):
    @abstractmethod
    def locked_operation(
        self, rental_id: int, *, actor_user_id: int, request_id: str = "", operation_reason: str = "",
    ) -> AbstractContextManager[RentalOperation]:
        """Commit on success and roll back all changes, including audit, on error."""
