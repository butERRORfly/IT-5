from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from backend.src.domain.fleet import CarInspectionResult


class InspectionType(StrEnum):
    PICKUP = "pickup"
    RETURN = "return"


@dataclass(frozen=True)
class Inspection:
    id: UUID
    rental_id: UUID
    inspection_type: InspectionType
    inspected_at: datetime
    mileage: int
    condition_description: str
    result: CarInspectionResult
    act_file_url: str | None = field(repr=False)


@dataclass(frozen=True)
class InspectionPhoto:
    id: UUID
    inspection_id: UUID
    uploaded_at: datetime
    file_url: str = field(repr=False)


@dataclass(frozen=True)
class InspectionDocuments:
    inspection_id: UUID
    inspection_type: InspectionType
    has_act: bool
    photo_ids: tuple[UUID, ...]
