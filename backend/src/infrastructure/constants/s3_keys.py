from uuid import UUID

from backend.src.domain.registration_request import RegistrationDocumentType


def upload_key(upload_id: UUID) -> str:
    return f"uploads/{upload_id}"


def registration_document_key(request_id: UUID, document_type: RegistrationDocumentType) -> str:
    return f"registration-requests/{request_id}/{document_type.value}"
