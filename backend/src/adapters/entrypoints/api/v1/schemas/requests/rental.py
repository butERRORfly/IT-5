from typing import Annotated
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StringConstraints, field_validator

from backend.src.adapters.entrypoints.api.v1.schemas.requests.period_page import PeriodPageQuery
from backend.src.domain.rental import RentalStatus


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


class RentalListQuery(PeriodPageQuery):
    id: UUID | None = None
    status: RentalStatus | None = None
    car_id: UUID | None = None
    period_from: AwareDatetime | None = Field(
        default=None, description="Начало интервала для пересечения с плановым периодом договора, включительно",
    )
    period_to: AwareDatetime | None = Field(
        default=None, description="Конец интервала для пересечения с плановым периодом договора, исключительно",
    )
