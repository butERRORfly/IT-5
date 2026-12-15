from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_payment_service,
    get_required_user_context,
    require_session_csrf,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.payment import PaymentCreateSchema
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    ApiErrorSchema,
    RENTAL_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.payment import PaymentResponseSchema
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import PaymentService
from backend.src.domain.payment import Payment

router = APIRouter(prefix="/rentals/{id}/payments")

_PAYMENT_ERRORS = {
    401: AUTHENTICATION_REQUIRED_RESPONSE,
    403: ACCESS_FORBIDDEN_RESPONSE,
    404: RENTAL_NOT_FOUND_RESPONSE,
    422: VALIDATION_ERROR_RESPONSE,
}
_PAYMENT_CONFLICT = {"model": ApiErrorSchema, "description": "Состояние договора не позволяет оплатить его"}


@router.post(
    "",
    response_model=PaymentResponseSchema,
    status_code=201,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **_PAYMENT_ERRORS,
        200: {"model": PaymentResponseSchema, "description": "Существующая незавершённая попытка"},
        409: _PAYMENT_CONFLICT,
    },
)
def create_payment(
        id: UUID,
        payload: PaymentCreateSchema,
        response: Response,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[PaymentService, Depends(get_payment_service)],
) -> Payment:
    payment, created = service.create(current, id, payload.payment_method)
    if not created:
        response.status_code = 200
    return payment


@router.get("", response_model=list[PaymentResponseSchema], responses=_PAYMENT_ERRORS)
def list_payments(
        id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[PaymentService, Depends(get_payment_service)],
) -> list[Payment]:
    return service.history(current, id)


@router.post(
    "/{payment_id}/reconcile",
    response_model=PaymentResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **_PAYMENT_ERRORS,
        404: {"model": ApiErrorSchema, "description": "Договор или платёж не найдены"},
        409: _PAYMENT_CONFLICT,
    },
)
def reconcile_payment(
        id: UUID,
        payment_id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[PaymentService, Depends(get_payment_service)],
) -> Payment:
    return service.reconcile(current, id, payment_id)
