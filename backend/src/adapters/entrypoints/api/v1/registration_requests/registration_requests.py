from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Query, Request, Response, UploadFile

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_registration_review_service,
    get_registration_storage,
    get_required_session,
    get_submit_registration_request,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import FILE_DOWNLOAD_RESPONSE, file_download_response
from backend.src.adapters.entrypoints.api.v1.schemas.requests.registration_request import (
    RegistrationRequestForm,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    REGISTRATION_REQUEST_CONFLICT_RESPONSE,
    REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE,
    REGISTRATION_REQUEST_NOT_FOUND_RESPONSE,
    UPLOAD_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.adapters.entrypoints.api.v1.schemas.responses.registration_request import (
    RegistrationRequestDetailSchema,
    RegistrationRequestPageSchema,
    RegistrationRequestSchema,
    RegistrationRequestStateSchema,
)
from backend.src.application.exceptions.registration_request import (
    InvalidRegistrationDocument,
    InvalidRegistrationDocumentSet,
)
from backend.src.application.services.submit_registration_request import (
    RegistrationDocumentReference,
    RegistrationDocumentUpload,
    SubmitRegistrationRequest,
)
from backend.src.domain.registration_request import RegistrationDocumentType
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import (
    DOCUMENT_SIGNATURES,
    MAX_DOCUMENT_BYTES,
    REGISTRATION_HISTORY_PAGE_SIZE,
)

router = APIRouter(prefix="/registration-requests")


@router.get(
    "",
    summary="История собственных регистрационных анкет",
    responses={401: AUTHENTICATION_REQUIRED_RESPONSE, 422: VALIDATION_ERROR_RESPONSE},
)
def list_own_registration_requests(
        response: Response,
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        page: Annotated[int, Query(ge=1)] = 1,
        page_size: Annotated[int, Query(ge=1, le=100)] = REGISTRATION_HISTORY_PAGE_SIZE,
) -> RegistrationRequestPageSchema:
    user, _ = session
    items, total = service.list_owned(user.id, page, page_size)
    response.headers["Cache-Control"] = "no-store"
    return RegistrationRequestPageSchema(
        items=[RegistrationRequestStateSchema.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/{request_id}",
    summary="Карточка собственной регистрационной анкеты",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        404: REGISTRATION_REQUEST_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_own_registration_request(
        request_id: UUID,
        response: Response,
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> RegistrationRequestDetailSchema:
    user, _ = session
    response.headers["Cache-Control"] = "no-store"
    return RegistrationRequestDetailSchema.model_validate(service.get_owned(request_id, user.id))


@router.post(
    "",
    summary="Подача регистрационной анкеты",
    status_code=201,
    description="Укажите два upload_id или приложите два файла.",
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: UPLOAD_NOT_FOUND_RESPONSE,
        409: REGISTRATION_REQUEST_CONFLICT_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def submit_registration_request(
        request: Request,
        form: Annotated[RegistrationRequestForm, Form(media_type="multipart/form-data")],
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[SubmitRegistrationRequest, Depends(get_submit_registration_request)],
) -> RegistrationRequestSchema:
    user, session_id = session
    require_csrf(request, session_id)
    registration_request = service.execute(
        user_id=user.id,
        full_name=form.full_name,
        passport_number=form.passport_number,
        driver_license=form.driver_license,
        phone=form.phone,
        uploads=_read_documents(form),
    )
    return RegistrationRequestSchema(
        id=registration_request.id,
        status=registration_request.status,
        submitted_at=registration_request.submitted_at,
    )


@router.get(
    "/{request_id}/documents/{document_id}",
    summary="Скачивание документа собственной регистрационной анкеты",
    responses={
        200: FILE_DOWNLOAD_RESPONSE,
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        404: REGISTRATION_DOCUMENT_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
    response_class=Response,
)
def download_own_registration_document(
        request_id: UUID,
        document_id: UUID,
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        storage: Annotated[ObjectStorageABC, Depends(get_registration_storage)],
) -> Response:
    user, _ = session
    document, content = service.download_document(request_id, document_id, storage, owner_user_id=user.id)
    return file_download_response(document.document_type.value, content)


def _read_documents(
        form: RegistrationRequestForm,
) -> tuple[RegistrationDocumentUpload | RegistrationDocumentReference, ...]:
    passport_id, license_id = form.passport_upload_id, form.driver_license_upload_id
    passport_file, license_file = form.passport_document, form.driver_license_document
    if passport_id is not None and license_id is not None and passport_file is None and license_file is None:
        return (
            RegistrationDocumentReference(RegistrationDocumentType.PASSPORT, passport_id),
            RegistrationDocumentReference(RegistrationDocumentType.DRIVER_LICENSE, license_id),
        )
    if passport_file is not None and license_file is not None and passport_id is None and license_id is None:
        return (
            _read_document(passport_file, "passport_document", RegistrationDocumentType.PASSPORT),
            _read_document(license_file, "driver_license_document", RegistrationDocumentType.DRIVER_LICENSE),
        )
    raise InvalidRegistrationDocumentSet()


def _read_document(
        upload: UploadFile,
        field: str,
        document_type: RegistrationDocumentType,
) -> RegistrationDocumentUpload:
    content = upload.file.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise InvalidRegistrationDocument(field)

    for signature, content_type in DOCUMENT_SIGNATURES.items():
        if content.startswith(signature):
            return RegistrationDocumentUpload(document_type, content, content_type)

    raise InvalidRegistrationDocument(field)
