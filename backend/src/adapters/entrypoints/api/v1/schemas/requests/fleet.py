from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import (
    AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field,
    StringConstraints, field_validator, model_validator,
)

from backend.src.adapters.entrypoints.api.v1.schemas.requests.period_page import PeriodPageQuery
from backend.src.domain.car import CarStatus
from backend.src.domain.fleet import CarDisposalType, CarDocumentType, CarInspectionResult
from backend.src.infrastructure.constants.constants import MAX_PRICE


def parse_rate(value: object) -> object:
    if not isinstance(value, str):
        raise ValueError("Укажите тариф десятичной строкой")
    return value


DailyRate = Annotated[Decimal, BeforeValidator(parse_rate, json_schema_input_type=str), Field(ge=0, le=MAX_PRICE, decimal_places=2)]
Brand = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60, pattern=r"^[^\x00]+$")]
Model = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00]+$")]


def normalize_plate(value: object) -> object:
    return "".join(value.split()).upper() if isinstance(value, str) else value


LicensePlate = Annotated[str, BeforeValidator(normalize_plate), Field(min_length=1, max_length=20, pattern=r"^[^\x00]+$")]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000, pattern=r"^[^\x00]+$")]


class CarDocumentUploadSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: CarDocumentType
    document_number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60, pattern=r"^[^\x00]+$")] | None = None
    upload_id: UUID


class CarCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vin: str = Field(pattern=r"^[A-Z0-9]{17}$")
    brand: Brand
    model: Model
    license_plate: LicensePlate
    daily_rate: DailyRate
    current_location_id: UUID
    documents: list[CarDocumentUploadSchema] = Field(min_length=3, max_length=3)

    @field_validator("vin", mode="before")
    @classmethod
    def normalize_vin(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


class CarUpdateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brand: Brand | None = None
    model: Model | None = None
    license_plate: LicensePlate | None = None
    daily_rate: DailyRate | None = None
    current_location_id: UUID | None = None

    @model_validator(mode="after")
    def check_changes(self) -> "CarUpdateSchema":
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно изменение")
        if any(getattr(self, name) is None for name in self.model_fields_set - {"current_location_id"}):
            raise ValueError("Удалить можно только текущую локацию")
        return self


class CarInspectionCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inspected_at: AwareDatetime
    mileage: int = Field(strict=True, ge=0, le=2_147_483_647)
    condition_description: Description
    result: CarInspectionResult
    act_upload_id: UUID | None = None


class CarDisposalCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    disposal_type: CarDisposalType
    decision_date: date
    reason: Description
    document_upload_id: UUID


class CarListQuery(PeriodPageQuery):
    id: UUID | None = None
    status: CarStatus | None = None
    location_id: UUID | None = None
    period_from: AwareDatetime | None = Field(
        default=None, description="Начало интервала поиска блокирующих договоров, включительно",
    )
    period_to: AwareDatetime | None = Field(
        default=None, description="Конец интервала поиска блокирующих договоров, исключительно",
    )
