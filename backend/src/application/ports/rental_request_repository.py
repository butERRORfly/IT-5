from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from backend.src.domain.car import Car
from backend.src.domain import fleet
from backend.src.domain.rental import Rental, RentalContractDetails, RentalListFilters, RentalListItem
from backend.src.domain.registration_request import RegistrationRequest
from backend.src.domain.rental_request import RentalRequest


class ClientRepositoryABC(ABC):
    @abstractmethod
    def get_approved_id(self, user_id: UUID) -> UUID | None: ...

    @abstractmethod
    def add_from_registration(self, registration: RegistrationRequest, created_at: datetime) -> None: ...


class FleetRepositoryABC(ABC):
    @abstractmethod
    def get_daily_rate(self, car_id: UUID) -> Decimal | None: ...

    @abstractmethod
    def get_car(self, car_id: UUID, *, for_update: bool = False) -> Car | None: ...

    @abstractmethod
    def get_existing_location_ids(self, location_ids: set[UUID]) -> set[UUID]: ...

    @abstractmethod
    def get_card(self, car_id: UUID, *, for_update: bool = False) -> fleet.FleetCar | None: ...

    @abstractmethod
    def list_cars(self, filters: fleet.FleetFilters) -> tuple[list[fleet.FleetCar], int]: ...

    @abstractmethod
    def list_available(self) -> list[fleet.FleetCar]: ...

    @abstractmethod
    def list_locations(self) -> list[fleet.FleetLocation]: ...

    @abstractmethod
    def list_documents(self, car_id: UUID) -> list[fleet.CarDocument]: ...

    @abstractmethod
    def get_disposal(self, car_id: UUID) -> fleet.CarDisposal | None: ...

    @abstractmethod
    def get_last_inspection(self, car_id: UUID) -> fleet.CarInspection | None: ...

    @abstractmethod
    def has_obligations(self, car_id: UUID) -> bool: ...

    @abstractmethod
    def list_obligation_ids(self, car_id: UUID) -> list[UUID]: ...

    @abstractmethod
    def has_location_conflict(self, car_id: UUID, location_id: UUID | None) -> bool: ...

    @abstractmethod
    def get_file_key(self, car_id: UUID, file_type: fleet.FleetFileType, record_id: UUID) -> str | None: ...

    @abstractmethod
    def add_car(self, car: fleet.FleetCar) -> None: ...

    @abstractmethod
    def add_document(self, document: fleet.CarDocument) -> None: ...

    @abstractmethod
    def add_inspection(self, inspection: fleet.CarInspection) -> None: ...

    @abstractmethod
    def add_disposal(self, disposal: fleet.CarDisposal) -> None: ...

    @abstractmethod
    def update_car(self, car_id: UUID, values: dict[str, object]) -> None: ...


class RentalRepositoryABC(ABC):
    @abstractmethod
    def calculate_cost(self, rate: Decimal, start_at: datetime, end_at: datetime) -> Decimal: ...

    @abstractmethod
    def add(self, rental: Rental) -> None: ...

    @abstractmethod
    def get_by_request_id(self, request_id: UUID) -> Rental | None: ...

    @abstractmethod
    def get_by_id(
            self, rental_id: UUID, *, client_id: UUID | None = None, for_update: bool = False,
    ) -> Rental | None: ...

    @abstractmethod
    def list_rentals(self, filters: RentalListFilters) -> tuple[list[RentalListItem], int]: ...

    @abstractmethod
    def get_contract_details(self, rental_id: UUID) -> RentalContractDetails | None: ...

    @abstractmethod
    def get_contract_file_key(self, rental_id: UUID, *, for_update: bool = False) -> str | None: ...

    @abstractmethod
    def mark_reserved(self, rental_id: UUID, signed_at: datetime, file_key: str) -> None: ...

    @abstractmethod
    def mark_confirmed(self, rental_id: UUID) -> None: ...

    @abstractmethod
    def mark_picked_up(self, rental_id: UUID, occurred_at: datetime) -> None: ...

    @abstractmethod
    def mark_returned(self, rental_id: UUID, occurred_at: datetime, location_id: UUID) -> None: ...

    @abstractmethod
    def mark_completed(self, rental_id: UUID, closed_at: datetime) -> None: ...

    @abstractmethod
    def mark_cancelled(self, rental_id: UUID) -> None: ...

    @abstractmethod
    def has_overlap(
            self, car_id: UUID, start_at: datetime, end_at: datetime, *, exclude_id: UUID | None = None,
    ) -> bool: ...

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
