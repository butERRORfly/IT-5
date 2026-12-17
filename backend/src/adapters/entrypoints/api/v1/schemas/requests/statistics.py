from datetime import timedelta
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from backend.src.domain.rental import RentalStatus


class StatisticsPeriod(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period_from: AwareDatetime
    period_to: AwareDatetime

    @model_validator(mode="after")
    def check_period(self) -> "StatisticsPeriod":
        if not timedelta(0) < self.period_to - self.period_from <= timedelta(days=3660):
            raise ValueError("Укажите возрастающий интервал длительностью до 3660 суток")
        return self


class StatisticsPage(StatisticsPeriod):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2_147_483_647)


class AvailableCarsQuery(StatisticsPage):
    location_id: UUID | None = None


class RentalRegistryQuery(StatisticsPage):
    client_id: UUID | None = None
    status: RentalStatus | None = None


class LoyalClientsQuery(StatisticsPage):
    min_rentals: int = Field(default=2, ge=1, le=2_147_483_647)
