from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from backend.src.domain.car import CarStatus


class CarDocumentType(StrEnum):
    STS = "sts"
    PTS = "pts"
    INSURANCE = "insurance"


class CarInspectionResult(StrEnum):
    PASSED = "passed"
    NEEDS_REPAIR = "needs_repair"
    UNFIT = "unfit"


class CarDisposalType(StrEnum):
    WRITE_OFF = "write_off"
    SALE = "sale"


class FleetFileType(StrEnum):
    DOCUMENT = "document"
    INSPECTION = "inspection"
    DISPOSAL = "disposal"


@dataclass(frozen=True)
class FleetCar:
    id: UUID
    vin: str
    brand: str
    model: str
    license_plate: str
    daily_rate: Decimal
    status: CarStatus
    current_location_id: UUID | None
    registered_at: datetime


@dataclass(frozen=True)
class FleetLocation:
    id: UUID
    name: str
    address: str


@dataclass(frozen=True)
class CarDocument:
    id: UUID
    car_id: UUID
    document_type: CarDocumentType
    document_number: str | None
    uploaded_at: datetime
    file_url: str = field(repr=False)


@dataclass(frozen=True)
class CarInspection:
    id: UUID
    car_id: UUID
    inspected_at: datetime
    mileage: int
    condition_description: str
    result: CarInspectionResult
    act_file_url: str | None = field(repr=False)

    @property
    def has_act(self) -> bool:
        return self.act_file_url is not None


@dataclass(frozen=True)
class CarDisposal:
    id: UUID
    car_id: UUID
    disposal_type: CarDisposalType
    decision_date: date
    reason: str
    document_url: str = field(repr=False)


@dataclass(frozen=True)
class FleetFilters:
    id: UUID | None = None
    status: CarStatus | None = None
    location_id: UUID | None = None
    period_from: datetime | None = None
    period_to: datetime | None = None
    page: int = 1
    page_size: int = 50
