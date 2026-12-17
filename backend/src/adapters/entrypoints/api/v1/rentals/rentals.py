from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_registration_storage,
    get_rental_closing_service,
    get_rental_operation_service,
    get_rental_service,
    get_required_user_context,
    require_session_csrf,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import PDF_DOWNLOAD_RESPONSE, file_download_response
from backend.src.adapters.entrypoints.api.v1.rentals.inspection_documents import inspection_document_links
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental import (
    CancelRentalRequestSchema,
    SignRentalRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    RENTAL_CANCEL_CONFLICT_RESPONSE,
    RENTAL_CONTRACT_UNAVAILABLE_RESPONSE,
    RENTAL_NOT_FOUND_RESPONSE,
    RENTAL_RECEIPT_NOT_FOUND_RESPONSE,
    RENTAL_SIGN_CONFLICT_RESPONSE,
    RENTAL_SIGN_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import RentalDetailsResponseSchema, RentalResponseSchema
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.rental_operation import RentalOperationService
from backend.src.application.services.rental import RentalService
from backend.src.application.services.rental_closing import RentalClosingService
from backend.src.domain.rental import Rental

router = APIRouter(prefix="/rentals")


@router.get(
    "/{id}",
    summary="Карточка договора аренды",
    response_model=RentalDetailsResponseSchema,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_rental(
        id: UUID,
        request: Request,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalOperationService, Depends(get_rental_operation_service)],
) -> RentalDetailsResponseSchema:
    rental, inspections, has_receipt = service.get_details(current, id)
    return RentalDetailsResponseSchema(
        **RentalResponseSchema.model_validate(rental).model_dump(),
        inspections=[inspection_document_links(request, rental.id, documents) for documents in inspections],
        receipt_url=request.url_for("download_rental_receipt", id=str(id)).path if has_receipt else None,
    )


@router.get(
    "/{id}/receipt",
    summary="Скачивание квитанции об оплате аренды",
    response_class=Response,
    responses={
        200: PDF_DOWNLOAD_RESPONSE,
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_RECEIPT_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def download_rental_receipt(
        id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalClosingService, Depends(get_rental_closing_service)],
) -> Response:
    contract_number, content = service.download(current, id, get_registration_storage)
    return file_download_response(f"receipt-{contract_number}", content)


@router.get(
    "/{id}/contract",
    summary="Скачивание договора аренды в PDF",
    response_class=Response,
    responses={
        200: PDF_DOWNLOAD_RESPONSE,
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
    summary="Подписание договора и резервирование автомобиля",
    response_model=RentalResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_SIGN_NOT_FOUND_RESPONSE,
        409: RENTAL_SIGN_CONFLICT_RESPONSE,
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
    summary="Отмена договора аренды",
    response_model=RentalResponseSchema,
    dependencies=[Depends(require_session_csrf)],
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        409: RENTAL_CANCEL_CONFLICT_RESPONSE,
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
