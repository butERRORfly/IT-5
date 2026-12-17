from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from backend.src.domain.car import CarStatus
from backend.src.domain.inspection import InspectionType
from backend.src.domain.rental import RentalStatus


class RentalResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
    billable_days: int = Field(description="Количество начатых 24-часовых периодов, минимум одни сутки")
    status: RentalStatus
    created_at: datetime
    signed_at: datetime | None
    actual_pickup_at: datetime | None
    actual_return_at: datetime | None
    actual_return_location_id: UUID | None
    closed_at: datetime | None


class RentalListItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
    is_returned: bool = Field(description="Фактическое время возврата зафиксировано")


class RentalPageSchema(BaseModel):
    items: list[RentalListItemSchema]
    page: int
    page_size: int
    total: int


class InspectionDocumentsSchema(BaseModel):
    inspection_id: UUID
    inspection_type: InspectionType
    act_url: str | None
    photo_urls: list[str]


class RentalDetailsResponseSchema(RentalResponseSchema):
    inspections: list[InspectionDocumentsSchema]
    receipt_url: str | None


class RentalInspectionResponseSchema(InspectionDocumentsSchema):
    rental_id: UUID
    rental_status: RentalStatus
    car_id: UUID
    car_status: CarStatus
    actual_pickup_at: datetime
    actual_return_at: datetime | None
    actual_return_location_id: UUID | None
    closed_at: datetime | None


class PickupResponseSchema(RentalInspectionResponseSchema):
    pass


class ReturnResponseSchema(RentalInspectionResponseSchema):
    actual_return_at: datetime
    actual_return_location_id: UUID


class CloseRentalResponseSchema(BaseModel):
    rental_id: UUID
    rental_status: RentalStatus
    car_id: UUID
    car_status: CarStatus
    actual_pickup_at: datetime | None
    actual_return_at: datetime | None
    actual_return_location_id: UUID | None
    closed_at: AwareDatetime
    receipt_url: str

    @field_validator("closed_at")
    @classmethod
    def normalize_closed_at(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)


EXISTING_RENTAL_RESPONSE = {"model": RentalResponseSchema, "description": "Существующий договор"}
