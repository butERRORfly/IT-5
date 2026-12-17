from sqlalchemy.orm import Session

from backend.src.application.ports.statistics_repository import StatisticsRepositoryABC
from backend.src.domain.statistics import StatisticsReport
from backend.src.infrastructure.database.statements.statistics import REPORT_STATEMENTS, REFRESH_MONTHLY_REVENUE


class PostgresStatisticsRepository(StatisticsRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def read(self, report: StatisticsReport, parameters: dict[str, object]) -> list[dict[str, object]]:
        return [dict(row) for row in self._session.execute(REPORT_STATEMENTS[report], parameters).mappings()]

    def refresh_monthly_revenue(self) -> None:
        self._session.execute(REFRESH_MONTHLY_REVENUE)
