from pydantic import BaseModel, ConfigDict, field_validator
from pydantic_core import PydanticCustomError

from backend.src.domain.payment import PaymentMethod


class PaymentCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_method: PaymentMethod

    @field_validator("payment_method", mode="before")
    @classmethod
    def validate_payment_method(cls, value: object) -> PaymentMethod:
        try:
            return PaymentMethod(value)
        except ValueError:
            raise PydanticCustomError(
                "invalid_payment_method", "Выберите способ оплаты card или bank_transfer",
            ) from None
