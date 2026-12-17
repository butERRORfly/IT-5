from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from uuid import UUID


class RentalStatus(StrEnum):
    DRAFT = "draft"
    RESERVED = "reserved"
    CONFIRMED = "confirmed"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class RentalListFilters:
    id: UUID | None
    status: RentalStatus | None
    car_id: UUID | None
    period_from: datetime | None
    period_to: datetime | None
    page: int
    page_size: int


@dataclass(frozen=True)
class RentalListItem:
    id: UUID
    request_id: UUID
    client_id: UUID
    car_id: UUID
    contract_number: str
    status: RentalStatus
    pickup_location_id: UUID
    return_location_id: UUID
    start_date: datetime
    end_date: datetime
    created_at: datetime
    signed_at: datetime | None
    actual_pickup_at: datetime | None
    actual_return_at: datetime | None
    actual_return_location_id: UUID | None
    closed_at: datetime | None
    is_returned: bool


@dataclass(frozen=True)
class Rental:
    id: UUID
    request_id: UUID
    client_id: UUID
    car_id: UUID
    pickup_location_id: UUID
    return_location_id: UUID
    contract_number: str
    start_date: datetime
    end_date: datetime
    daily_rate_at_booking: Decimal
    total_cost: Decimal
    status: RentalStatus
    created_at: datetime
    signed_at: datetime | None = None
    actual_pickup_at: datetime | None = None
    actual_return_at: datetime | None = None
    actual_return_location_id: UUID | None = None
    closed_at: datetime | None = None

    @property
    def billable_days(self) -> int:
        return billable_days(self.start_date, self.end_date)


def billable_days(start_date: datetime, end_date: datetime) -> int:
    duration = end_date.astimezone(UTC) - start_date.astimezone(UTC)
    days, remainder = divmod(duration, timedelta(days=1))
    return max(1, days + bool(remainder))


@dataclass(frozen=True)
class RentalContractDetails:
    full_name: str = field(repr=False)
    passport_number: str = field(repr=False)
    driver_license: str = field(repr=False)
    phone: str = field(repr=False)
    brand: str
    model: str
    vin: str
    license_plate: str
    pickup_name: str
    pickup_address: str
    return_name: str
    return_address: str
