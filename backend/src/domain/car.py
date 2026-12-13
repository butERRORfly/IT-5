from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class CarStatus(StrEnum):
    AVAILABLE = "available"
    RENTED = "rented"
    MAINTENANCE = "maintenance"
    WRITTEN_OFF = "written_off"
    SOLD = "sold"


@dataclass(frozen=True)
class Car:
    status: CarStatus
    current_location_id: UUID | None
