from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict

from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental_request import (
    RentalRequestCreateSchema,
)
from backend.src.domain.rental_request import RentalRequestStatus


class RentalRequestResponseSchema(RentalRequestCreateSchema):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    client_id: UUID
    status: RentalRequestStatus
    submitted_at: datetime
    reviewed_at: datetime | None
    rejection_reason: str | None
