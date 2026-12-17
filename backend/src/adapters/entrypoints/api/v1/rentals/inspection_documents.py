from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_registration_storage,
    get_rental_operation_service,
    get_required_user_context,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import FILE_DOWNLOAD_RESPONSE, file_download_response
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    INSPECTION_DOCUMENT_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import InspectionDocumentsSchema
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.rental_operation import RentalOperationService
from backend.src.domain.inspection import InspectionDocuments

router = APIRouter(prefix="/rentals/{id}/inspections/{inspection_id}")

_DOWNLOAD_RESPONSES = {
    200: FILE_DOWNLOAD_RESPONSE,
    401: AUTHENTICATION_REQUIRED_RESPONSE,
    403: ACCESS_FORBIDDEN_RESPONSE,
    404: INSPECTION_DOCUMENT_NOT_FOUND_RESPONSE,
    422: VALIDATION_ERROR_RESPONSE,
    503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
}


@router.get("/act", summary="Скачивание акта договорного осмотра", response_class=Response, responses=_DOWNLOAD_RESPONSES)
def download_inspection_act(
        id: UUID,
        inspection_id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalOperationService, Depends(get_rental_operation_service)],
) -> Response:
    content = service.download(current, id, inspection_id, get_registration_storage)
    return file_download_response(f"inspection-act-{inspection_id}", content)


@router.get(
    "/photos/{photo_id}", summary="Скачивание фотографии договорного осмотра",
    response_class=Response, responses=_DOWNLOAD_RESPONSES,
)
def download_inspection_photo(
        id: UUID,
        inspection_id: UUID,
        photo_id: UUID,
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[RentalOperationService, Depends(get_rental_operation_service)],
) -> Response:
    content = service.download(current, id, inspection_id, get_registration_storage, photo_id=photo_id)
    return file_download_response(f"inspection-photo-{photo_id}", content)


def inspection_document_links(
        request: Request, rental_id: UUID, documents: InspectionDocuments,
) -> InspectionDocumentsSchema:
    params = {"id": str(rental_id), "inspection_id": str(documents.inspection_id)}
    return InspectionDocumentsSchema(
        inspection_id=documents.inspection_id,
        inspection_type=documents.inspection_type,
        act_url=request.url_for("download_inspection_act", **params).path if documents.has_act else None,
        photo_urls=[
            request.url_for("download_inspection_photo", **params, photo_id=str(photo_id)).path
            for photo_id in documents.photo_ids
        ],
    )
