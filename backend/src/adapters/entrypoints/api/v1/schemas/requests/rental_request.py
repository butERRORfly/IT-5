from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator


class RentalRequestCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    car_id: UUID
    pickup_location_id: UUID
    return_location_id: UUID
    requested_start_at: AwareDatetime
    requested_end_at: AwareDatetime

    @field_validator("requested_start_at", "requested_end_at", mode="before")
    @classmethod
    def parse_datetime(cls, value: object) -> datetime:
        if isinstance(value, datetime):
            return value
        if not isinstance(value, str):
            raise ValueError("Укажите дату и время в формате ISO 8601 со смещением")
        return datetime.fromisoformat(value)
