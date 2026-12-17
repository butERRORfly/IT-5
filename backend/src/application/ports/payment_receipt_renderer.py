from abc import ABC, abstractmethod

from backend.src.domain.payment import Payment
from backend.src.domain.rental import Rental


class PaymentReceiptRendererABC(ABC):
    @abstractmethod
    def render(self, rental: Rental, payment: Payment) -> bytes: ...
