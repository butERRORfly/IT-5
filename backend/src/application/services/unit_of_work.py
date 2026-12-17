from abc import ABC, abstractmethod
from uuid import UUID

from backend.src.application.ports.inspection_repository import InspectionRepositoryABC
from backend.src.application.ports.payment_repository import PaymentRepositoryABC
from backend.src.application.ports.registration_request_repository import RegistrationRequestRepositoryABC
from backend.src.application.ports.rental_request_repository import (
    ClientRepositoryABC,
    FleetRepositoryABC,
    RentalRepositoryABC,
    RentalRequestRepositoryABC,
)
from backend.src.application.ports.statistics_repository import StatisticsRepositoryABC
from backend.src.application.ports.user_repository import UserRepositoryABC
from backend.src.application.ports.user_session_repository import UserSessionRepositoryABC


class UnitOfWorkABC(ABC):
    users: UserRepositoryABC
    sessions: UserSessionRepositoryABC
    clients: ClientRepositoryABC
    fleet: FleetRepositoryABC
    rentals: RentalRepositoryABC
    inspections: InspectionRepositoryABC
    payments: PaymentRepositoryABC
    statistics: StatisticsRepositoryABC
    rental_requests: RentalRequestRepositoryABC
    registration_requests: RegistrationRequestRepositoryABC

    def __enter__(self) -> "UnitOfWorkABC":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.rollback()

    @abstractmethod
    def set_actor_user_id(self, actor_user_id: UUID) -> None: ...

    @abstractmethod
    def set_rental_cancellation_reason(self, reason: str) -> None: ...

    @abstractmethod
    def set_rental_resolution_note(self, note: str | None) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
