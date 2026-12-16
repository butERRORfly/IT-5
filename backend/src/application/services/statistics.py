from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.statistics import StatisticsReport


class StatisticsService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def read(self, report: StatisticsReport, parameters: dict[str, object]) -> list[dict[str, object]]:
        with self._uow as uow:
            return uow.statistics.read(report, parameters)

    def refresh_monthly_revenue(self) -> None:
        with self._uow as uow:
            uow.statistics.refresh_monthly_revenue()
            uow.commit()
