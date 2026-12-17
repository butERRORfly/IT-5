from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, field_validator

from backend.src.adapters.entrypoints.api.v1.schemas.requests.fleet import Description
from backend.src.domain.fleet import CarInspectionResult


class InspectionRequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    occurred_at: AwareDatetime
    mileage: int = Field(strict=True, ge=0, le=2_147_483_647)
    condition_description: Description
    result: CarInspectionResult
    act_upload_id: UUID
    photo_upload_ids: list[UUID] = Field(min_length=1, json_schema_extra={"uniqueItems": True})

    @field_validator("occurred_at", mode="before")
    @classmethod
    def parse_event_time(cls, value: object) -> datetime:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            return datetime.fromisoformat(value)
        raise ValueError("Укажите фактическое время в формате ISO 8601 со смещением")

    @field_validator("photo_upload_ids")
    @classmethod
    def check_unique_photos(cls, upload_ids: list[UUID]) -> list[UUID]:
        if len(set(upload_ids)) != len(upload_ids):
            raise ValueError("Укажите разные идентификаторы фотографий")
        return upload_ids


class PickupRequestSchema(InspectionRequestSchema):
    identity_verified: StrictBool


class ReturnRequestSchema(InspectionRequestSchema):
    actual_return_location_id: UUID


class CloseRentalRequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    discrepancies_resolved: StrictBool = Field(description="Подтверждение сверки при первом закрытии")
    resolution_note: Description | None = Field(
        default=None,
        description="Пояснение при просрочке, возврате в другую локацию или неудовлетворительном осмотре",
    )
