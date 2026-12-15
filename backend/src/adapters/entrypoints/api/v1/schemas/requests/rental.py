from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, field_validator


class SignRentalRequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accepted: StrictBool = Field(json_schema_extra={"const": True})
    contract_upload_id: UUID

    @field_validator("accepted")
    @classmethod
    def validate_accepted(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Подтвердите принятие условий договора")
        return value


class CancelRentalRequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500, pattern=r"^[^\x00]+$")
    ]
