from abc import ABC, abstractmethod

from backend.src.domain.statistics import StatisticsReport


class StatisticsRepositoryABC(ABC):
    @abstractmethod
    def read(self, report: StatisticsReport, parameters: dict[str, object]) -> list[dict[str, object]]: ...

    @abstractmethod
    def refresh_monthly_revenue(self) -> None: ...
