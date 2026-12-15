from abc import ABC, abstractmethod

from backend.src.domain.rental import Rental, RentalContractDetails


class RentalContractRendererABC(ABC):
    @abstractmethod
    def render(self, rental: Rental, details: RentalContractDetails) -> bytes: ...
