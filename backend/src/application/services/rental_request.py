from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPeriod,
    LocationNotFound,
    RentalAlreadyExists,
    RentalRequestCannotBeCancelled,
    RentalRequestNotFound,
)
from backend.src.application.services.client_access import find_rental_client_id
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.car import CarStatus
from backend.src.domain.rental_request import RentalRequest, RentalRequestStatus


class RentalRequestService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def submit(
        self,
        user_id: UUID,
        car_id: UUID,
        pickup_location_id: UUID,
        return_location_id: UUID,
        requested_start_at: datetime,
        requested_end_at: datetime,
    ) -> RentalRequest:
        submitted_at = datetime.now(UTC)
        if requested_start_at.utcoffset() is None or requested_end_at.utcoffset() is None:
            raise InvalidRentalPeriod()
        try:
            requested_start_at = requested_start_at.astimezone(UTC)
            requested_end_at = requested_end_at.astimezone(UTC)
        except OverflowError as exc:
            raise InvalidRentalPeriod() from exc
        if requested_end_at <= requested_start_at:
            raise InvalidRentalPeriod(field="requested_end_at")

        with self._uow as uow:
            client_id = self._get_client_id(uow, user_id)
            car = uow.fleet.get_car(car_id)
            if car is None:
                raise CarNotFound()

            locations = uow.fleet.get_existing_location_ids({pickup_location_id, return_location_id})
            if pickup_location_id not in locations:
                raise LocationNotFound("pickup_location_id")
            if return_location_id not in locations:
                raise LocationNotFound("return_location_id")

            reason = None
            if car.status is not CarStatus.AVAILABLE:
                reason = "Автомобиль недоступен для выдачи"
            elif car.current_location_id != pickup_location_id:
                reason = "Автомобиль находится вне выбранной точки выдачи"
            elif uow.rentals.has_overlap(car_id, requested_start_at, requested_end_at):
                reason = "Автомобиль занят на выбранный период"

            rental_request = RentalRequest(
                id=uuid4(),
                client_id=client_id,
                car_id=car_id,
                pickup_location_id=pickup_location_id,
                return_location_id=return_location_id,
                requested_start_at=requested_start_at,
                requested_end_at=requested_end_at,
                status=RentalRequestStatus.REJECTED if reason else RentalRequestStatus.APPROVED,
                submitted_at=submitted_at,
                reviewed_at=datetime.now(UTC),
                rejection_reason=reason,
            )
            uow.rental_requests.add(rental_request)
            uow.commit()
        return rental_request

    def get(self, user_id: UUID, request_id: UUID) -> RentalRequest:
        with self._uow as uow:
            client_id = self._get_client_id(uow, user_id)
            rental_request = uow.rental_requests.get_owned(request_id, client_id)
            if rental_request is None:
                raise RentalRequestNotFound()
            return rental_request

    def cancel(self, user_id: UUID, request_id: UUID) -> RentalRequest:
        with self._uow as uow:
            client_id = self._get_client_id(uow, user_id)
            rental_request = uow.rental_requests.get_owned(request_id, client_id, for_update=True)
            if rental_request is None:
                raise RentalRequestNotFound()
            if rental_request.status is RentalRequestStatus.CANCELLED:
                return rental_request
            if rental_request.status not in (
                RentalRequestStatus.PENDING,
                RentalRequestStatus.APPROVED,
            ):
                raise RentalRequestCannotBeCancelled()
            if uow.rentals.exists_for_request(request_id):
                raise RentalAlreadyExists()

            uow.rental_requests.cancel(request_id)
            uow.commit()
            return replace(rental_request, status=RentalRequestStatus.CANCELLED)

    @staticmethod
    def _get_client_id(uow: UnitOfWorkABC, user_id: UUID) -> UUID:
        roles = uow.users.get_role_codes(user_id)
        client_id = find_rental_client_id(uow, user_id, roles)
        if client_id is None:
            raise ClientApprovalRequired()
        return client_id
