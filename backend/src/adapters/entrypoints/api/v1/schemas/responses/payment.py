from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.src.domain.payment import PaymentMethod, PaymentStatus
from backend.src.infrastructure.constants.constants import PAYMENT_EXISTING_ATTEMPT_DESCRIPTION


class PaymentResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    rental_id: UUID
    amount: Decimal
    payment_method: PaymentMethod
    status: PaymentStatus
    created_at: datetime
    confirmed_at: datetime | None


PAYMENT_EXISTING_ATTEMPT_RESPONSE = {
    "model": PaymentResponseSchema,
    "description": PAYMENT_EXISTING_ATTEMPT_DESCRIPTION,
}
