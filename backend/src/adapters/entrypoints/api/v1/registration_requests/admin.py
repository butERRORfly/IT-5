from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_admin_session,
    get_registration_review_service,
    get_registration_storage,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import FILE_DOWNLOAD_RESPONSE, file_download_response
from backend.src.adapters.entrypoints.api.v1.schemas.requests.registration_request import RegistrationDecisionSchema
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    REGISTRATION_DECISION_CONFLICT_RESPONSE,
    REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE,
    REGISTRATION_REQUEST_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.registration_request import (
    RegistrationRequestDetailSchema,
    RegistrationRequestStateSchema,
)
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.domain.registration_request import RegistrationRequestStatus
from backend.src.domain.user import User

router = APIRouter(
    prefix="/admin/registration-requests",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)


@router.get("", summary="Список регистрационных анкет по статусу")
def list_registration_requests(
        response: Response,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        status: RegistrationRequestStatus = RegistrationRequestStatus.PENDING,
        limit: Annotated[int, Query(ge=1, le=100)] = 30,
        offset: Annotated[int, Query(ge=0)] = 0,
) -> list[RegistrationRequestStateSchema]:
    response.headers["Cache-Control"] = "no-store"
    return [
        RegistrationRequestStateSchema.model_validate(item)
        for item in service.list_by_status(status, limit, offset)
    ]


@router.get(
    "/{request_id}",
    summary="Карточка регистрационной анкеты для рассмотрения",
    responses={404: REGISTRATION_REQUEST_NOT_FOUND_RESPONSE},
)
def get_registration_request(
        request_id: UUID,
        response: Response,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> RegistrationRequestDetailSchema:
    response.headers["Cache-Control"] = "no-store"
    return RegistrationRequestDetailSchema.model_validate(service.get(request_id))


@router.get(
    "/{request_id}/documents/{document_id}",
    summary="Скачивание документа регистрационной анкеты администратором",
    responses={
        200: FILE_DOWNLOAD_RESPONSE,
        404: REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
    response_class=Response,
)
def download_registration_document(
        request_id: UUID,
        document_id: UUID,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        storage: Annotated[ObjectStorageABC, Depends(get_registration_storage)],
) -> Response:
    document, content = service.download_document(request_id, document_id, storage)
    return file_download_response(document.document_type.value, content)


@router.post(
    "/{request_id}/decision",
    summary="Решение по регистрационной анкете",
    responses={
        404: REGISTRATION_REQUEST_NOT_FOUND_RESPONSE,
        409: REGISTRATION_DECISION_CONFLICT_RESPONSE,
    },
)
def decide_registration_request(
        request_id: UUID,
        payload: RegistrationDecisionSchema,
        request: Request,
        response: Response,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> RegistrationRequestStateSchema:
    reviewer, session_id = session
    require_csrf(request, session_id)
    response.headers["Cache-Control"] = "no-store"
    return RegistrationRequestStateSchema.model_validate(
        service.decide(request_id, reviewer.id, payload.status, payload.reason)
    )
