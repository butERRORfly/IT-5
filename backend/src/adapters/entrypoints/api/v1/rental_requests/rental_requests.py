from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_rental_request_service,
    get_rental_service,
    require_client,
    require_session_csrf,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental_request import (
    RentalRequestCreateSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    RENTAL_DRAFT_CONFLICT_RESPONSE,
    RENTAL_REQUEST_CONFLICT_RESPONSE,
    RENTAL_REQUEST_NOT_FOUND_RESPONSE,
    RENTAL_REQUEST_RESOURCE_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import EXISTING_RENTAL_RESPONSE, RentalResponseSchema
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental_request import (
    RentalRequestResponseSchema,
)
from backend.src.application.services.rental import RentalService
from backend.src.application.services.rental_request import RentalRequestService
from backend.src.domain.rental import Rental
from backend.src.domain.rental_request import RentalRequest

router = APIRouter(prefix="/rental-requests")

_REQUEST_ERRORS = {
    401: AUTHENTICATION_REQUIRED_RESPONSE,
    403: ACCESS_FORBIDDEN_RESPONSE,
    422: VALIDATION_ERROR_RESPONSE,
}
_OWNED_REQUEST_ERRORS = {
    **_REQUEST_ERRORS,
    404: RENTAL_REQUEST_NOT_FOUND_RESPONSE,
}


@router.post(
    "",
    summary="Подача заявки на аренду",
    response_model=RentalRequestResponseSchema,
    status_code=201,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **_REQUEST_ERRORS,
        404: RENTAL_REQUEST_RESOURCE_NOT_FOUND_RESPONSE,
    },
)
def submit_rental_request(
        payload: RentalRequestCreateSchema,
        client_id: Annotated[UUID, Depends(require_client)],
        service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.submit(
        client_id=client_id,
        car_id=payload.car_id,
        pickup_location_id=payload.pickup_location_id,
        return_location_id=payload.return_location_id,
        requested_start_at=payload.requested_start_at,
        requested_end_at=payload.requested_end_at,
    )


@router.get(
    "/{id}",
    summary="Карточка заявки на аренду",
    response_model=RentalRequestResponseSchema,
    responses=_OWNED_REQUEST_ERRORS,
)
def get_rental_request(
        id: UUID,
        client_id: Annotated[UUID, Depends(require_client)],
        service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.get(client_id, id)


@router.post(
    "/{id}/cancel",
    summary="Отмена заявки на аренду",
    response_model=RentalRequestResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **_OWNED_REQUEST_ERRORS,
        409: RENTAL_REQUEST_CONFLICT_RESPONSE,
    },
)
def cancel_rental_request(
        id: UUID,
        client_id: Annotated[UUID, Depends(require_client)],
        service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.cancel(client_id, id)


@router.post(
    "/{id}/rental",
    summary="Создание или получение договора по заявке",
    response_model=RentalResponseSchema,
    status_code=201,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **_OWNED_REQUEST_ERRORS,
        200: EXISTING_RENTAL_RESPONSE,
        409: RENTAL_DRAFT_CONFLICT_RESPONSE,
    },
)
def create_rental_draft(
        id: UUID,
        response: Response,
        client_id: Annotated[UUID, Depends(require_client)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Rental:
    rental, created = service.create_draft(client_id, id)
    if not created:
        response.status_code = 200
    return rental
