from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import get_admin_session, get_statistics_service
from backend.src.adapters.entrypoints.api.v1.schemas.requests.statistics import (
    AvailableCarsQuery, LoyalClientsQuery, RentalRegistryQuery, StatisticsPage, StatisticsPeriod,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE, AUTHENTICATION_REQUIRED_RESPONSE, VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.statistics import (
    AvailableCarRow, CarRankingRow, LocationRevenueRow, LoyalClientRow,
    MonthlyRevenueRow, RentalRegistryRow, RequestStatusCounts, UnpaidRentalRow,
)
from backend.src.application.services.statistics import StatisticsService
from backend.src.domain.statistics import StatisticsReport
from backend.src.domain.user import User

router = APIRouter(
    prefix="/admin/statistics",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)



@router.get("/available-cars", summary="Свободные автомобили на заданный полуоткрытый период", dependencies=[Depends(get_admin_session)])
def available_cars(
        query: Annotated[AvailableCarsQuery, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[AvailableCarRow]:
    rows = service.read(StatisticsReport.AVAILABLE_CARS, query.model_dump())
    return [AvailableCarRow.model_validate(row) for row in rows]



@router.get("/rentals", summary="Реестр договоров с локациями и подтверждённой оплатой", dependencies=[Depends(get_admin_session)])
def rental_registry(
        query: Annotated[RentalRegistryQuery, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[RentalRegistryRow]:
    rows = service.read(StatisticsReport.RENTALS, query.model_dump())
    return [RentalRegistryRow.model_validate(row) for row in rows]



@router.get("/location-revenue", summary="Выручка по пунктам выдачи на дату подтверждения оплаты", dependencies=[Depends(get_admin_session)])
def location_revenue(
        query: Annotated[StatisticsPage, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[LocationRevenueRow]:
    rows = service.read(StatisticsReport.LOCATION_REVENUE, query.model_dump())
    return [LocationRevenueRow.model_validate(row) for row in rows]



@router.get("/loyal-clients", summary="Клиенты по количеству договоров, закрытых в периоде", dependencies=[Depends(get_admin_session)])
def loyal_clients(
        query: Annotated[LoyalClientsQuery, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[LoyalClientRow]:
    rows = service.read(StatisticsReport.LOYAL_CLIENTS, query.model_dump())
    return [LoyalClientRow.model_validate(row) for row in rows]



@router.get("/request-statuses", summary="Текущие состояния заявок, поданных в периоде", dependencies=[Depends(get_admin_session)])
def request_statuses(
        query: Annotated[StatisticsPeriod, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> RequestStatusCounts:
    rows = service.read(StatisticsReport.REQUEST_STATUSES, query.model_dump())
    return RequestStatusCounts.model_validate(rows[0])



@router.get("/unpaid-rentals", summary="Резервы без подтверждённой оплаты и последняя попытка", dependencies=[Depends(get_admin_session)])
def unpaid_rentals(
        query: Annotated[StatisticsPage, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[UnpaidRentalRow]:
    rows = service.read(StatisticsReport.UNPAID_RENTALS, query.model_dump())
    return [UnpaidRentalRow.model_validate(row) for row in rows]



@router.get("/monthly-revenue", summary="Полные UTC-месяцы, изменение к предыдущему месяцу и накопительный итог", dependencies=[Depends(get_admin_session)])
def monthly_revenue(
        query: Annotated[StatisticsPeriod, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[MonthlyRevenueRow]:
    rows = service.read(StatisticsReport.MONTHLY_REVENUE, query.model_dump())
    return [MonthlyRevenueRow.model_validate(row) for row in rows]



@router.get("/car-ranking", summary="Рейтинг по фактическим арендам, выручке и доле времени использования", dependencies=[Depends(get_admin_session)])
def car_ranking(
        query: Annotated[StatisticsPage, Query()],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> list[CarRankingRow]:
    rows = service.read(StatisticsReport.CAR_RANKING, query.model_dump())
    return [CarRankingRow.model_validate(row) for row in rows]



@router.post("/monthly-revenue/refresh", summary="Обновление снимка помесячной выручки", status_code=204)
def refresh_monthly_revenue(
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[StatisticsService, Depends(get_statistics_service)],
) -> Response:
    require_csrf(request, session[1])
    service.refresh_monthly_revenue()
    return Response(status_code=204)
