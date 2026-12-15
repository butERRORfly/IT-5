from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from backend.src.domain.car import Car
from backend.src.domain.registration_request import RegistrationRequest
from backend.src.domain.rental_request import RentalRequest


class ClientRepositoryABC(ABC):
    @abstractmethod
    def get_approved_id(self, user_id: UUID) -> UUID | None: ...

    @abstractmethod
    def add_from_registration(self, registration: RegistrationRequest, created_at: datetime) -> None: ...


class FleetRepositoryABC(ABC):
    @abstractmethod
    def get_car(self, car_id: UUID) -> Car | None: ...

    @abstractmethod
    def get_existing_location_ids(self, location_ids: set[UUID]) -> set[UUID]: ...


class RentalRepositoryABC(ABC):
    @abstractmethod
    def has_overlap(self, car_id: UUID, start_at: datetime, end_at: datetime) -> bool: ...

    @abstractmethod
    def exists_for_request(self, request_id: UUID) -> bool: ...


class RentalRequestRepositoryABC(ABC):
    @abstractmethod
    def add(self, rental_request: RentalRequest) -> None: ...

    @abstractmethod
    def get_owned(
        self, request_id: UUID, client_id: UUID, *, for_update: bool = False
    ) -> RentalRequest | None: ...

    @abstractmethod
    def cancel(self, request_id: UUID) -> None: ...
