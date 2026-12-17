from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import get_create_upload, get_required_user_context
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.upload import UploadResponseSchema
from backend.src.application.exceptions.registration_request import InvalidRegistrationDocument
from backend.src.application.exceptions.upload import InvalidUploadFile, UploadPurposeForbidden
from backend.src.application.services.create_upload import CreateUpload
from backend.src.application.services.file_storage import upload_content_type
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.domain.files import UploadPurpose
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES

router = APIRouter(prefix="/uploads")
_REGISTRATION_PURPOSES = frozenset({UploadPurpose.PASSPORT, UploadPurpose.DRIVER_LICENSE})


@router.post(
    "",
    summary="Временная загрузка файла",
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
        current: Annotated[CurrentUserContext, Depends(get_required_user_context)],
        service: Annotated[CreateUpload, Depends(get_create_upload)],
        purpose: Annotated[UploadPurpose, Form()],
        file: Annotated[UploadFile, File()],
) -> UploadResponseSchema:
    require_csrf(request, current.session_id)
    _require_upload_access(current, purpose)
    content = file.file.read(MAX_DOCUMENT_BYTES + 1)
    content_type = upload_content_type(content, purpose)
    if content_type is None:
        if purpose in _REGISTRATION_PURPOSES:
            raise InvalidRegistrationDocument("file")
        raise InvalidUploadFile()

    return UploadResponseSchema.model_validate(service.execute(current.user.id, purpose, content, content_type))


def _require_upload_access(current: CurrentUserContext, purpose: UploadPurpose) -> None:
    if purpose in _REGISTRATION_PURPOSES:
        return
    allowed = current.can_rent if purpose is UploadPurpose.SIGNED_CONTRACT else "admin" in current.roles
    if not allowed:
        raise UploadPurposeForbidden()
