from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from backend.src.domain.payment import PaymentMethod, PaymentStatus

PAYMENT_CURRENCY = "RUB"


@dataclass(frozen=True)
class PaymentOrder:
    attempt_id: UUID
    rental_id: UUID
    amount: Decimal
    payment_method: PaymentMethod
    currency: str = PAYMENT_CURRENCY


@dataclass(frozen=True)
class PaymentResult:
    order: PaymentOrder
    status: PaymentStatus
    external_transaction_id: str | None


class PaymentProviderABC(ABC):
    @abstractmethod
    def submit(self, order: PaymentOrder) -> PaymentResult: ...

    @abstractmethod
    def get_result(self, attempt_id: UUID) -> PaymentResult | None: ...
