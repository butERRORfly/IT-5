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
    PAYMENT_CONFLICT_RESPONSE,
    PAYMENT_ERROR_RESPONSES,
    PAYMENT_RECONCILE_NOT_FOUND_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.payment import (
    PAYMENT_EXISTING_ATTEMPT_RESPONSE,
    PaymentResponseSchema,
)
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import PaymentService
from backend.src.domain.payment import Payment

router = APIRouter(prefix="/rentals/{id}/payments")


@router.post(
    "",
    summary="Создание или возврат текущей попытки оплаты",
    response_model=PaymentResponseSchema,
    status_code=201,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **PAYMENT_ERROR_RESPONSES,
        200: PAYMENT_EXISTING_ATTEMPT_RESPONSE,
        409: PAYMENT_CONFLICT_RESPONSE,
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


@router.get(
    "",
    summary="История попыток оплаты договора",
    response_model=list[PaymentResponseSchema],
    responses=PAYMENT_ERROR_RESPONSES,
)
def list_payments(
        id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[PaymentService, Depends(get_payment_service)],
) -> list[Payment]:
    return service.history(current, id)


@router.post(
    "/{payment_id}/reconcile",
    summary="Сверка результата попытки оплаты",
    response_model=PaymentResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        **PAYMENT_ERROR_RESPONSES,
        404: PAYMENT_RECONCILE_NOT_FOUND_RESPONSE,
        409: PAYMENT_CONFLICT_RESPONSE,
    },
)
def reconcile_payment(
        id: UUID,
        payment_id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[PaymentService, Depends(get_payment_service)],
) -> Payment:
    return service.reconcile(current, id, payment_id)
