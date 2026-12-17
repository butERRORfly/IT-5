from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from backend.src.application.ports.rental_request_repository import (
    ClientRepositoryABC,
    RentalRepositoryABC,
    RentalRequestRepositoryABC,
)
from backend.src.domain.registration_request import RegistrationRequest as DomainRegistrationRequest
from backend.src.domain.rental import Rental as RentalEntity
from backend.src.domain.rental import RentalContractDetails, RentalListFilters, RentalListItem, RentalStatus
from backend.src.domain.rental_request import RentalRequest, RentalRequestStatus
from backend.src.infrastructure.database.models.client import Client
from backend.src.infrastructure.database.models.rental import Rental
from backend.src.infrastructure.database.models.rental_request import (
    RentalRequest as RentalRequestModel,
)
from backend.src.infrastructure.database.statements.rental_request import (
    approved_client_id_statement,
    cancel_rental_statement,
    complete_rental_statement,
    confirm_rental_statement,
    owned_rental_request_statement,
    pickup_rental_statement,
    rental_by_id_statement,
    rental_by_request_id_statement,
    rental_contract_details_statement,
    rental_contract_file_key_statement,
    rental_cost_statement,
    rental_exists_for_request_statement,
    rental_overlap_statement,
    rental_page_statement,
    reserve_rental_statement,
    return_rental_statement,
)


class PostgresClientRepository(ClientRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_approved_id(self, user_id: UUID) -> UUID | None:
        statement = approved_client_id_statement(user_id)
        return self._session.scalars(statement).one_or_none()

    def add_from_registration(self, registration: DomainRegistrationRequest, created_at: datetime) -> None:
        self._session.add(
            Client(
                id=uuid4(),
                user_id=registration.user_id,
                registration_request_id=registration.id,
                full_name=registration.full_name,
                passport_number=registration.passport_number,
                driver_license=registration.driver_license,
                phone=registration.phone,
                created_at=created_at,
            )
        )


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
        statement = rental_by_request_id_statement(request_id)
        return self._to_rental(self._session.scalars(statement).one_or_none())

    def get_by_id(
        self, rental_id: UUID, *, client_id: UUID | None = None, for_update: bool = False,
    ) -> RentalEntity | None:
        statement = rental_by_id_statement(rental_id, client_id=client_id, for_update=for_update)
        return self._to_rental(self._session.scalars(statement).one_or_none())

    def list_rentals(self, filters: RentalListFilters) -> tuple[list[RentalListItem], int]:
        rows = self._session.execute(rental_page_statement(filters)).mappings().all()
        items = []
        for row in rows:
            if row["id"] is None:
                continue
            values = dict(row)
            values.pop("total")
            values["status"] = RentalStatus(values["status"])
            items.append(RentalListItem(**values))
        return items, rows[0]["total"]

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

    def get_contract_details(self, rental_id: UUID) -> RentalContractDetails | None:
        statement = rental_contract_details_statement(rental_id)
        details = self._session.execute(statement).mappings().one_or_none()
        return RentalContractDetails(**details) if details is not None else None

    def get_contract_file_key(self, rental_id: UUID, *, for_update: bool = False) -> str | None:
        statement = rental_contract_file_key_statement(rental_id, for_update=for_update)
        return self._session.scalars(statement).one_or_none()

    def mark_reserved(self, rental_id: UUID, signed_at: datetime, file_key: str) -> None:
        self._session.execute(reserve_rental_statement(rental_id, signed_at, file_key))

    def mark_confirmed(self, rental_id: UUID) -> None:
        self._session.execute(confirm_rental_statement(rental_id))

    def mark_picked_up(self, rental_id: UUID, occurred_at: datetime) -> None:
        self._session.execute(pickup_rental_statement(rental_id, occurred_at))

    def mark_returned(self, rental_id: UUID, occurred_at: datetime, location_id: UUID) -> None:
        self._session.execute(return_rental_statement(rental_id, occurred_at, location_id))

    def mark_completed(self, rental_id: UUID, closed_at: datetime) -> None:
        self._session.execute(complete_rental_statement(rental_id, closed_at))

    def mark_cancelled(self, rental_id: UUID) -> None:
        self._session.execute(cancel_rental_statement(rental_id))

    def calculate_cost(self, rate: Decimal, start_at: datetime, end_at: datetime) -> Decimal:
        return self._session.execute(rental_cost_statement(rate, start_at, end_at)).scalar_one()

    def has_overlap(
        self, car_id: UUID, start_at: datetime, end_at: datetime, *, exclude_id: UUID | None = None,
    ) -> bool:
        statement = rental_overlap_statement(car_id, start_at, end_at, exclude_id=exclude_id)
        return self._session.execute(statement).scalar_one()

    def exists_for_request(self, request_id: UUID) -> bool:
        statement = rental_exists_for_request_statement(request_id)
        return self._session.execute(statement).scalar_one()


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
        statement = owned_rental_request_statement(request_id, client_id, for_update=for_update)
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
