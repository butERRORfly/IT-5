from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from backend.src.application.ports.rental_request_repository import (
    ClientRepositoryABC,
    FleetRepositoryABC,
    RentalRepositoryABC,
    RentalRequestRepositoryABC,
)
from backend.src.domain.car import Car, CarStatus
from backend.src.domain.rental import Rental as RentalEntity, RentalStatus
from backend.src.domain.rental_request import RentalRequest, RentalRequestStatus
from backend.src.infrastructure.database.models.car import Car as CarModel
from backend.src.infrastructure.database.models.client import Client
from backend.src.infrastructure.database.models.location import Location
from backend.src.infrastructure.database.models.registration_request import RegistrationRequest
from backend.src.infrastructure.database.models.rental import Rental
from backend.src.infrastructure.database.models.rental_request import (
    RentalRequest as RentalRequestModel,
)


class PostgresClientRepository(ClientRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_approved_id(self, user_id: UUID) -> UUID | None:
        statement = (
            select(Client.id)
            .join(RegistrationRequest, RegistrationRequest.id == Client.registration_request_id)
            .where(
                Client.user_id == user_id,
                RegistrationRequest.user_id == user_id,
                RegistrationRequest.status == "approved",
            )
        )
        return self._session.scalars(statement).one_or_none()


class PostgresFleetRepository(FleetRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_daily_rate(self, car_id: UUID) -> Decimal | None:
        statement = select(CarModel.daily_rate).where(CarModel.id == car_id)
        return self._session.scalars(statement).one_or_none()

    def get_car(self, car_id: UUID) -> Car | None:
        statement = select(CarModel.status, CarModel.current_location_id).where(CarModel.id == car_id)
        car = self._session.execute(statement).one_or_none()
        if car is None:
            return None
        return Car(status=CarStatus(car.status), current_location_id=car.current_location_id)

    def get_existing_location_ids(self, location_ids: set[UUID]) -> set[UUID]:
        statement = select(Location.id).where(Location.id.in_(location_ids))
        return set(self._session.scalars(statement))


class PostgresRentalRepository(RentalRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, rental: RentalEntity) -> None:
        self._session.add(
            Rental(
                id=rental.id,
                request_id=rental.request_id,
                client_id=rental.client_id,
                car_id=rental.car_id,
                pickup_location_id=rental.pickup_location_id,
                return_location_id=rental.return_location_id,
                contract_number=rental.contract_number,
                start_date=rental.start_date,
                end_date=rental.end_date,
                daily_rate_at_booking=rental.daily_rate_at_booking,
                total_cost=rental.total_cost,
                status=rental.status.value,
                created_at=rental.created_at,
            )
        )

    def get_by_request_id(self, request_id: UUID) -> RentalEntity | None:
        statement = select(Rental).options(defer(Rental.contract_file_url)).where(Rental.request_id == request_id)
        return self._to_rental(self._session.scalars(statement).one_or_none())

    def get_by_id(self, rental_id: UUID, *, client_id: UUID | None = None) -> RentalEntity | None:
        statement = select(Rental).options(defer(Rental.contract_file_url)).where(Rental.id == rental_id)
        if client_id is not None:
            statement = statement.where(Rental.client_id == client_id)
        return self._to_rental(self._session.scalars(statement).one_or_none())

    @staticmethod
    def _to_rental(rental: Rental | None) -> RentalEntity | None:
        if rental is None:
            return None
        return RentalEntity(
            id=rental.id,
            request_id=rental.request_id,
            client_id=rental.client_id,
            car_id=rental.car_id,
            pickup_location_id=rental.pickup_location_id,
            return_location_id=rental.return_location_id,
            contract_number=rental.contract_number,
            start_date=rental.start_date,
            end_date=rental.end_date,
            daily_rate_at_booking=rental.daily_rate_at_booking,
            total_cost=rental.total_cost,
            status=RentalStatus(rental.status),
            created_at=rental.created_at,
            signed_at=rental.signed_at,
            actual_pickup_at=rental.actual_pickup_at,
            actual_return_at=rental.actual_return_at,
            actual_return_location_id=rental.actual_return_location_id,
            closed_at=rental.closed_at,
        )

    def has_overlap(self, car_id: UUID, start_at: datetime, end_at: datetime) -> bool:
        matching = select(Rental.id).where(
            Rental.car_id == car_id,
            Rental.start_date < end_at,
            Rental.end_date > start_at,
            Rental.status.in_((RentalStatus.RESERVED, RentalStatus.CONFIRMED, RentalStatus.ACTIVE)),
        )
        return self._session.execute(select(matching.exists())).scalar_one()

    def exists_for_request(self, request_id: UUID) -> bool:
        matching = select(Rental.id).where(Rental.request_id == request_id)
        return self._session.execute(select(matching.exists())).scalar_one()


class PostgresRentalRequestRepository(RentalRequestRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, rental_request: RentalRequest) -> None:
        self._session.add(
            RentalRequestModel(
                id=rental_request.id,
                client_id=rental_request.client_id,
                car_id=rental_request.car_id,
                pickup_location_id=rental_request.pickup_location_id,
                return_location_id=rental_request.return_location_id,
                requested_start_at=rental_request.requested_start_at,
                requested_end_at=rental_request.requested_end_at,
                status=rental_request.status.value,
                submitted_at=rental_request.submitted_at,
                reviewed_at=rental_request.reviewed_at,
                rejection_reason=rental_request.rejection_reason,
            )
        )

    def get_owned(
        self, request_id: UUID, client_id: UUID, *, for_update: bool = False
    ) -> RentalRequest | None:
        statement = select(RentalRequestModel).where(
            RentalRequestModel.id == request_id,
            RentalRequestModel.client_id == client_id,
        )
        if for_update:
            statement = statement.with_for_update()
        rental_request = self._session.scalars(statement).one_or_none()
        if rental_request is None:
            return None
        return RentalRequest(
            id=rental_request.id,
            client_id=rental_request.client_id,
            car_id=rental_request.car_id,
            pickup_location_id=rental_request.pickup_location_id,
            return_location_id=rental_request.return_location_id,
            requested_start_at=rental_request.requested_start_at,
            requested_end_at=rental_request.requested_end_at,
            status=RentalRequestStatus(rental_request.status),
            submitted_at=rental_request.submitted_at,
            reviewed_at=rental_request.reviewed_at,
            rejection_reason=rental_request.rejection_reason,
        )

    def cancel(self, request_id: UUID) -> None:
        rental_request = self._session.get_one(RentalRequestModel, request_id)
        rental_request.status = RentalRequestStatus.CANCELLED.value
