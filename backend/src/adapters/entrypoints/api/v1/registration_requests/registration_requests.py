from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Request, UploadFile

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_required_session,
    get_submit_registration_request,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.registration_request import (
    RegistrationRequestForm,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    REGISTRATION_REQUEST_CONFLICT_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.registration_request import (
    RegistrationRequestSchema,
)
from backend.src.application.exceptions.registration_request import InvalidRegistrationDocument
from backend.src.application.services.submit_registration_request import (
    RegistrationDocumentUpload,
    SubmitRegistrationRequest,
)
from backend.src.domain.registration_request import RegistrationDocumentType
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import DOCUMENT_SIGNATURES, MAX_DOCUMENT_BYTES

router = APIRouter(prefix="/registration-requests")


@router.post(
    "",
    status_code=201,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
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
        uploads=(
            _read_document(form.passport_document, "passport_document", RegistrationDocumentType.PASSPORT),
            _read_document(
                form.driver_license_document,
                "driver_license_document",
                RegistrationDocumentType.DRIVER_LICENSE,
            ),
        ),
    )
    return RegistrationRequestSchema(
        id=registration_request.id,
        status=registration_request.status,
        submitted_at=registration_request.submitted_at,
    )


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
