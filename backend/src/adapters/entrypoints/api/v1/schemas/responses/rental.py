from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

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


EXISTING_RENTAL_RESPONSE = {"model": RentalResponseSchema, "description": "Существующий договор"}
