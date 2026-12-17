from datetime import datetime
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


class PeriodPageQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period_from: AwareDatetime | None = None
    period_to: AwareDatetime | None = None
    page: int = Field(default=1, ge=1, le=2_147_483_647)
    page_size: int = Field(default=50, ge=1, le=100)

    @field_validator("period_from", "period_to", mode="before")
    @classmethod
    def parse_period(cls, value: object) -> object:
        return datetime.fromisoformat(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_period(self) -> Self:
        if (self.period_from is None) != (self.period_to is None):
            raise ValueError("Передайте обе границы периода")
        if self.period_from is not None and self.period_to is not None and self.period_from >= self.period_to:
            raise ValueError("Конец периода должен быть позже начала")
        return self
