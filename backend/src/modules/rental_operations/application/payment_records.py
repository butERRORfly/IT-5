from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class PaymentStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


@dataclass(frozen=True)
class Payment:
    id: int
    rental_id: int
    amount: Decimal
    status: PaymentStatus
    receipt_file_url: str | None = None


class PaymentNotConfirmed(ValueError):
    """The rental does not have a single confirmed payment."""


class RentalPayments(ABC):
    """Payment access scoped to the current rental operation."""

    @abstractmethod
    def get_confirmed_payment(self, rental_id: int) -> Payment:
        """Read the confirmed attempt. The caller checks the contract total."""

    @abstractmethod
    def attach_receipt(self, payment_id: int, file_key: str) -> Payment:
        """Attach a receipt once and return the payment with its saved key."""
