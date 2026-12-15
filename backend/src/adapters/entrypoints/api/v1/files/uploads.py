from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import get_create_upload, get_required_session
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.upload import UploadResponseSchema
from backend.src.application.exceptions.registration_request import InvalidRegistrationDocument
from backend.src.application.services.create_upload import CreateUpload
from backend.src.domain.registration_request import RegistrationDocumentType
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import DOCUMENT_SIGNATURES, MAX_DOCUMENT_BYTES

router = APIRouter(prefix="/uploads")


@router.post(
    "",
    status_code=201,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
        503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    },
)
def create_upload(
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[CreateUpload, Depends(get_create_upload)],
        purpose: Annotated[RegistrationDocumentType, Form()],
        file: Annotated[UploadFile, File()],
) -> UploadResponseSchema:
    user, session_id = session
    require_csrf(request, session_id)
    content = file.file.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise InvalidRegistrationDocument("file")
    content_type = next(
        (content_type for signature, content_type in DOCUMENT_SIGNATURES.items() if content.startswith(signature)),
        None,
    )
    if content_type is None:
        raise InvalidRegistrationDocument("file")

    return UploadResponseSchema.model_validate(service.execute(user.id, purpose, content, content_type))
