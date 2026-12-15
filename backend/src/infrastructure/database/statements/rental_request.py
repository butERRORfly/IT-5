from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import defer

from backend.src.domain.rental import RentalStatus
from backend.src.infrastructure.database.models.car import Car
from backend.src.infrastructure.database.models.client import Client
from backend.src.infrastructure.database.models.registration_request import RegistrationRequest
from backend.src.infrastructure.database.models.rental import Rental
from backend.src.infrastructure.database.models.rental_request import RentalRequest


def approved_client_id_statement(user_id: UUID) -> Select[UUID]:
    return (
        select(Client.id)
        .join(RegistrationRequest, RegistrationRequest.id == Client.registration_request_id)
        .where(
            Client.user_id == user_id,
            RegistrationRequest.user_id == user_id,
            RegistrationRequest.status == "approved",
        )
    )


def rental_overlap_statement(car_id: UUID, start_at: datetime, end_at: datetime) -> Select[bool]:
    matching = select(Rental.id).where(
        Rental.car_id == car_id,
        Rental.start_date < end_at,
        Rental.end_date > start_at,
        Rental.status.in_((RentalStatus.RESERVED, RentalStatus.CONFIRMED, RentalStatus.ACTIVE)),
    )
    return select(matching.exists())


def rental_exists_for_request_statement(request_id: UUID) -> Select[bool]:
    matching = select(Rental.id).where(Rental.request_id == request_id)
    return select(matching.exists())


def owned_rental_request_statement(
        request_id: UUID, client_id: UUID, *, for_update: bool = False,
) -> Select[RentalRequest]:
    statement = select(RentalRequest).where(
        RentalRequest.id == request_id,
        RentalRequest.client_id == client_id,
    )
    if for_update:
        statement = statement.with_for_update()
    return statement


def car_daily_rate_statement(car_id: UUID) -> Select[Decimal]:
    return select(Car.daily_rate).where(Car.id == car_id)


def rental_by_request_id_statement(request_id: UUID) -> Select[Rental]:
    return (
        select(Rental)
        .options(defer(Rental.contract_file_url))
        .where(Rental.request_id == request_id)
    )


def rental_by_id_statement(
        rental_id: UUID, *, client_id: UUID | None = None,
) -> Select[Rental]:
    statement = select(Rental).options(defer(Rental.contract_file_url)).where(Rental.id == rental_id)
    if client_id is not None:
        statement = statement.where(Rental.client_id == client_id)
    return statement
