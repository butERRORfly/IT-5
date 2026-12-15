from uuid import UUID

from backend.src.domain.files import GeneratedDocumentPurpose, UploadPurpose
from backend.src.domain.registration_request import RegistrationDocumentType

UPLOAD_PREFIX = "uploads/"


def upload_key(upload_id: UUID) -> str:
    return f"{UPLOAD_PREFIX}{upload_id}"


def registration_document_key(request_id: UUID, document_type: RegistrationDocumentType) -> str:
    return f"registration-requests/{request_id}/{document_type.value}"


def prepared_upload_key(purpose: UploadPurpose, document_id: UUID) -> str:
    return f"prepared-documents/{purpose.value}/{document_id}"


def generated_document_key(purpose: GeneratedDocumentPurpose, document_id: UUID) -> str:
    return f"generated-documents/{purpose.value}/{document_id}.pdf"
