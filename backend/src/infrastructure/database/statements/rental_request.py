from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, Update, func, select, true, update
from sqlalchemy.orm import aliased, defer

from backend.src.domain.rental import RentalListFilters, RentalStatus
from backend.src.infrastructure.database.models.car import Car
from backend.src.infrastructure.database.models.client import Client
from backend.src.infrastructure.database.models.registration_request import RegistrationRequest
from backend.src.infrastructure.database.models.location import Location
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


def blocking_rentals(car_id):
    return select(Rental.id).where(
        Rental.car_id == car_id,
        Rental.status.in_((RentalStatus.RESERVED, RentalStatus.CONFIRMED, RentalStatus.ACTIVE)),
    )


def overlapping_rentals(car_id, start_at: datetime, end_at: datetime):
    return blocking_rentals(car_id).where(
        Rental.start_date < end_at,
        Rental.end_date > start_at,
    )


def rental_overlap_statement(
    car_id: UUID, start_at: datetime, end_at: datetime, *, exclude_id: UUID | None = None,
) -> Select[bool]:
    return select(func.public.car_has_booking(car_id, start_at, end_at, exclude_id))


def rental_cost_statement(rate: Decimal, start_at: datetime, end_at: datetime):
    return select(func.public.rental_cost(rate, start_at, end_at))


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


def rental_car_statement(car_id: UUID, *, for_update: bool = False) -> Select[str, UUID | None]:
    statement = select(Car.status, Car.current_location_id).where(Car.id == car_id)
    return statement.with_for_update() if for_update else statement


def car_daily_rate_statement(car_id: UUID) -> Select[Decimal]:
    return select(Car.daily_rate).where(Car.id == car_id)


def rental_by_request_id_statement(request_id: UUID) -> Select[Rental]:
    return (
        select(Rental)
        .options(defer(Rental.contract_file_url))
        .where(Rental.request_id == request_id)
    )


def rental_by_id_statement(
        rental_id: UUID, *, client_id: UUID | None = None, for_update: bool = False,
) -> Select[Rental]:
    statement = select(Rental).options(defer(Rental.contract_file_url)).where(Rental.id == rental_id)
    if client_id is not None:
        statement = statement.where(Rental.client_id == client_id)
    if for_update:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return statement


def rental_page_statement(filters: RentalListFilters) -> Select:
    conditions = [
        column == value
        for column, value in ((Rental.id, filters.id), (Rental.status, filters.status), (Rental.car_id, filters.car_id))
        if value is not None
    ]
    if filters.period_from is not None and filters.period_to is not None:
        conditions.extend((Rental.start_date < filters.period_to, Rental.end_date > filters.period_from))

    page = (
        select(
            Rental.id, Rental.request_id, Rental.client_id, Rental.car_id, Rental.contract_number, Rental.status,
            Rental.pickup_location_id, Rental.return_location_id, Rental.start_date, Rental.end_date,
            Rental.created_at, Rental.signed_at, Rental.actual_pickup_at, Rental.actual_return_at,
            Rental.actual_return_location_id, Rental.closed_at, Rental.actual_return_at.is_not(None).label("is_returned"),
        )
        .where(*conditions)
        .order_by(Rental.id.desc())
        .offset((filters.page - 1) * filters.page_size)
        .limit(filters.page_size)
        .subquery("rental_page")
    )
    count = select(func.count().label("total")).select_from(Rental).where(*conditions).subquery("rental_count")
    # One snapshot for the count and page. The count remains available for an empty page.
    return select(page, count.c.total).select_from(count.outerjoin(page, true())).order_by(page.c.id.desc())


def rental_contract_details_statement(rental_id: UUID) -> Select:
    pickup = aliased(Location)
    dropoff = aliased(Location)
    return (
        select(
            Client.full_name,
            Client.passport_number,
            Client.driver_license,
            Client.phone,
            Car.brand,
            Car.model,
            Car.vin,
            Car.license_plate,
            pickup.name.label("pickup_name"),
            pickup.address.label("pickup_address"),
            dropoff.name.label("return_name"),
            dropoff.address.label("return_address"),
        )
        .select_from(Rental)
        .join(Client, Rental.client_id == Client.id)
        .join(Car, Rental.car_id == Car.id)
        .join(pickup, Rental.pickup_location_id == pickup.id)
        .join(dropoff, Rental.return_location_id == dropoff.id)
        .where(Rental.id == rental_id, Rental.status == RentalStatus.DRAFT)
    )


def rental_contract_file_key_statement(
    rental_id: UUID, *, for_update: bool = False,
) -> Select[str | None]:
    statement = select(Rental.contract_file_url).where(Rental.id == rental_id)
    if for_update:
        # A draft row must also be locked when checking an uncertain commit.
        return statement.with_for_update()
    return statement.where(Rental.status != RentalStatus.DRAFT)


def reserve_rental_statement(rental_id: UUID, signed_at: datetime, file_key: str) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(
        status=RentalStatus.RESERVED.value,
        signed_at=signed_at,
        contract_file_url=file_key,
    )


def confirm_rental_statement(rental_id: UUID) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(status=RentalStatus.CONFIRMED.value)


def pickup_rental_statement(rental_id: UUID, occurred_at: datetime) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(
        status=RentalStatus.ACTIVE.value, actual_pickup_at=occurred_at,
    )


def return_rental_statement(rental_id: UUID, occurred_at: datetime, location_id: UUID) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(
        actual_return_at=occurred_at, actual_return_location_id=location_id,
    )


def complete_rental_statement(rental_id: UUID, closed_at: datetime) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(
        status=RentalStatus.COMPLETED.value, closed_at=closed_at,
    )


def cancel_rental_statement(rental_id: UUID) -> Update:
    return update(Rental).where(Rental.id == rental_id).values(status=RentalStatus.CANCELLED.value)
