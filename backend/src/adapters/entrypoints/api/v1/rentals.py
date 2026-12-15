from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_registration_storage,
    get_rental_service,
    get_required_user_context,
    require_session_csrf,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import file_download_response
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental import (
    CancelRentalRequestSchema,
    SignRentalRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    ApiErrorSchema,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    RENTAL_CONTRACT_UNAVAILABLE_RESPONSE,
    RENTAL_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import RentalResponseSchema
from backend.src.application.services.file_storage import PDF_MEDIA_TYPE
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.rental import RentalService
from backend.src.domain.rental import Rental

router = APIRouter(prefix="/rentals")


@router.get(
    "/{id}",
    response_model=RentalResponseSchema,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_rental(
        id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Rental:
    return service.get(current, id)


@router.get(
    "/{id}/contract",
    response_class=Response,
    responses={
        200: {"content": {PDF_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}}},
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        409: RENTAL_CONTRACT_UNAVAILABLE_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def download_rental_contract(
        id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Response:
    contract_number, content = service.download_contract(current, id, get_registration_storage)
    return file_download_response(contract_number, content)


@router.post(
    "/{id}/sign",
    response_model=RentalResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: {"model": ApiErrorSchema, "description": "Договор или загрузка не найдены"},
        409: {"model": ApiErrorSchema, "description": "Договор уже подписан, недоступен или возник конфликт резерва"},
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def sign_rental(
        id: UUID,
        payload: SignRentalRequestSchema,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Rental:
    return service.sign(current, id, payload.contract_upload_id, get_registration_storage)


@router.post(
    "/{id}/cancel",
    response_model=RentalResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        409: {"model": ApiErrorSchema, "description": "Договор нельзя отменить в текущем состоянии"},
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def cancel_rental(
        id: UUID,
        payload: CancelRentalRequestSchema,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Rental:
    return service.cancel(current, id, payload.reason)
