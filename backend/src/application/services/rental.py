from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPrice,
    RentalNotFound,
    RentalRequestNotApproved,
    RentalRequestNotFound,
)
from backend.src.application.services.client_access import find_rental_client_id
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.rental import Rental, RentalStatus, billable_days
from backend.src.domain.rental_request import RentalRequestStatus

_MAX_PRICE = Decimal("9999999999.99")
_CENT = Decimal("0.01")


class RentalService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def create_draft(self, user_id: UUID, request_id: UUID) -> tuple[Rental, bool]:
        with self._uow as uow:
            roles = uow.users.get_role_codes(user_id)
            client_id = find_rental_client_id(uow, user_id, roles)
            if client_id is None:
                raise ClientApprovalRequired()

            request = uow.rental_requests.get_owned(request_id, client_id, for_update=True)
            if request is None:
                raise RentalRequestNotFound()
            existing = uow.rentals.get_by_request_id(request.id)
            if existing is not None:
                return existing, False
            if request.status is not RentalRequestStatus.APPROVED:
                raise RentalRequestNotApproved()

            rate = uow.fleet.get_daily_rate(request.car_id)
            if rate is None:
                raise CarNotFound()
            if not rate.is_finite() or not 0 <= rate <= _MAX_PRICE:
                raise InvalidRentalPrice()

            days = billable_days(request.requested_start_at, request.requested_end_at)
            total_cost = rate * days
            if total_cost > _MAX_PRICE:
                raise InvalidRentalPrice()

            rental_id = uuid4()
            rental = Rental(
                id=rental_id,
                request_id=request.id,
                client_id=request.client_id,
                car_id=request.car_id,
                pickup_location_id=request.pickup_location_id,
                return_location_id=request.return_location_id,
                contract_number=f"R-{rental_id.hex}",
                start_date=request.requested_start_at,
                end_date=request.requested_end_at,
                daily_rate_at_booking=rate.quantize(_CENT),
                total_cost=total_cost.quantize(_CENT),
                status=RentalStatus.DRAFT,
                created_at=datetime.now(UTC),
            )
            uow.rentals.add(rental)
            uow.commit()
            return rental, True

    def get(self, user_id: UUID, rental_id: UUID) -> Rental:
        with self._uow as uow:
            roles = uow.users.get_role_codes(user_id)
            client_id = None
            if "admin" not in roles:
                client_id = find_rental_client_id(uow, user_id, roles)
                if client_id is None:
                    raise ClientApprovalRequired()

            rental = uow.rentals.get_by_id(rental_id, client_id=client_id)
            if rental is None:
                raise RentalNotFound()
            return rental
