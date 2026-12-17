from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_admin_session,
    get_registration_storage,
    get_rental_closing_service,
    get_rental_operation_service,
    get_rental_service,
)
from backend.src.adapters.entrypoints.api.v1.rentals.inspection_documents import inspection_document_links
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental import RentalListQuery
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental_operation import (
    CloseRentalRequestSchema,
    PickupRequestSchema,
    ReturnRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    RENTAL_CLOSE_CONFLICT_RESPONSE,
    RENTAL_CLOSE_NOT_FOUND_RESPONSE,
    RENTAL_PICKUP_CONFLICT_RESPONSE,
    RENTAL_PICKUP_NOT_FOUND_RESPONSE,
    RENTAL_RETURN_CONFLICT_RESPONSE,
    RENTAL_RETURN_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import (
    CloseRentalResponseSchema,
    PickupResponseSchema,
    RentalPageSchema,
    ReturnResponseSchema,
)
from backend.src.application.services.rental import RentalService
from backend.src.application.services.rental_closing import RentalClosingService
from backend.src.application.services.rental_operation import Pickup, RentalOperationService, Return
from backend.src.domain.rental import RentalListFilters
from backend.src.domain.user import User

router = APIRouter(prefix="/admin/rentals")


@router.get(
    "",
    summary="Реестр договоров аренды с фильтрами",
    dependencies=[Depends(get_admin_session)],
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def list_admin_rentals(
        query: Annotated[RentalListQuery, Query()],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> RentalPageSchema:
    filters = RentalListFilters(**query.model_dump())
    items, total = service.list_rentals(filters)
    return RentalPageSchema.model_validate({
        "items": items, "page": filters.page, "page_size": filters.page_size, "total": total,
    })


@router.post(
    "/{id}/pickup",
    summary="Фактическая выдача автомобиля",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_PICKUP_NOT_FOUND_RESPONSE,
        409: RENTAL_PICKUP_CONFLICT_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def pickup_rental(
        id: UUID,
        payload: PickupRequestSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RentalOperationService, Depends(get_rental_operation_service)],
) -> PickupResponseSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    rental, car_status, documents = service.pickup(admin.id, id, Pickup(**payload.model_dump()), get_registration_storage)
    links = inspection_document_links(request, rental.id, documents)
    return PickupResponseSchema(
        rental_id=rental.id, rental_status=rental.status, car_id=rental.car_id, car_status=car_status,
        actual_pickup_at=payload.occurred_at, actual_return_at=rental.actual_return_at,
        actual_return_location_id=rental.actual_return_location_id, closed_at=rental.closed_at,
        **links.model_dump(),
    )


@router.post(
    "/{id}/return",
    summary="Фактический возврат автомобиля",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_RETURN_NOT_FOUND_RESPONSE,
        409: RENTAL_RETURN_CONFLICT_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def return_rental(
        id: UUID,
        payload: ReturnRequestSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RentalOperationService, Depends(get_rental_operation_service)],
) -> ReturnResponseSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    rental, car_status, documents = service.return_car(
        admin.id, id, Return(**payload.model_dump()), get_registration_storage,
    )
    links = inspection_document_links(request, rental.id, documents)
    return ReturnResponseSchema.model_validate({
        "rental_id": rental.id,
        "rental_status": rental.status,
        "car_id": rental.car_id,
        "car_status": car_status,
        "actual_pickup_at": rental.actual_pickup_at,
        "actual_return_at": rental.actual_return_at,
        "actual_return_location_id": rental.actual_return_location_id,
        "closed_at": rental.closed_at,
        **links.model_dump(),
    })


@router.post(
    "/{id}/close",
    summary="Закрытие договора аренды и формирование PDF-квитанции",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_CLOSE_NOT_FOUND_RESPONSE,
        409: RENTAL_CLOSE_CONFLICT_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def close_rental(
        id: UUID,
        payload: CloseRentalRequestSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RentalClosingService, Depends(get_rental_closing_service)],
) -> CloseRentalResponseSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    rental, car_status = service.close(
        admin.id, id, payload.discrepancies_resolved, payload.resolution_note, get_registration_storage,
    )
    return CloseRentalResponseSchema.model_validate({
        "rental_id": rental.id,
        "rental_status": rental.status,
        "car_id": rental.car_id,
        "car_status": car_status,
        "actual_pickup_at": rental.actual_pickup_at,
        "actual_return_at": rental.actual_return_at,
        "actual_return_location_id": rental.actual_return_location_id,
        "closed_at": rental.closed_at,
        "receipt_url": request.url_for("download_rental_receipt", id=str(rental.id)).path,
    })
