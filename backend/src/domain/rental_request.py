from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class RentalRequestStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class RentalRequest:
    id: UUID
    client_id: UUID
    car_id: UUID
    pickup_location_id: UUID
    return_location_id: UUID
    requested_start_at: datetime
    requested_end_at: datetime
    status: RentalRequestStatus
    submitted_at: datetime
    reviewed_at: datetime | None
    rejection_reason: str | None
