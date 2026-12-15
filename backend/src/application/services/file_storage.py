import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID, uuid4

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.upload import InvalidUploadFile, UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.validate_upload import validate_upload
from backend.src.domain.files import GeneratedDocumentPurpose, UploadPurpose
from backend.src.infrastructure.constants.constants import DOCUMENT_SIGNATURES, MAX_DOCUMENT_BYTES
from backend.src.infrastructure.constants.s3_keys import generated_document_key, prepared_upload_key

logger = logging.getLogger(__name__)

PDF_MEDIA_TYPE = "application/pdf"
UPLOAD_MEDIA_TYPES: dict[UploadPurpose, frozenset[str]] = {
    UploadPurpose.SIGNED_CONTRACT: frozenset({PDF_MEDIA_TYPE}),
    UploadPurpose.INSPECTION_PHOTO: frozenset({"image/png", "image/jpeg"}),
}
DOCUMENT_MEDIA_TYPES = frozenset(DOCUMENT_SIGNATURES.values())


@dataclass(frozen=True)
class StoredDocument:
    key: str
    content_type: str
    size_bytes: int


@dataclass(frozen=True)
class PreparedUpload(StoredDocument):
    expires_at: datetime
    digest: bytes


def upload_content_type(content: bytes, purpose: UploadPurpose) -> str | None:
    if not 0 < len(content) <= MAX_DOCUMENT_BYTES:
        return None
    allowed = UPLOAD_MEDIA_TYPES.get(purpose, DOCUMENT_MEDIA_TYPES)
    for signature, content_type in DOCUMENT_SIGNATURES.items():
        if content_type in allowed and content.startswith(signature):
            return content_type
    return None


def prepare_upload(
        upload_id: UUID,
        actor: UUID,
        purpose: UploadPurpose,
        *,
        storage: ObjectStorageABC,
        destination_key: str | None = None,
) -> PreparedUpload:
    upload = validate_upload(upload_id, actor, purpose, storage=storage)
    if not 0 < upload.size_bytes <= MAX_DOCUMENT_BYTES:
        raise ObjectStorageUnavailable()

    try:
        content = storage.get(upload.key)
    except ObjectStorageUnavailable:
        if upload.expires_at <= datetime.now(UTC):
            raise UploadNotFound() from None
        raise
    if upload.expires_at <= datetime.now(UTC):
        raise UploadNotFound()
    if len(content) != upload.size_bytes or upload_content_type(content, purpose) != upload.content_type:
        raise ObjectStorageUnavailable()

    key = destination_key if destination_key is not None else prepared_upload_key(purpose, uuid4())
    _put_new_document(storage, key, content, upload.content_type)
    return PreparedUpload(key, upload.content_type, len(content), upload.expires_at, sha256(content).digest())


def store_generated_document(
        content: bytes,
        purpose: GeneratedDocumentPurpose,
        *,
        storage: ObjectStorageABC,
) -> StoredDocument:
    if not 0 < len(content) <= MAX_DOCUMENT_BYTES or not content.startswith(b"%PDF-"):
        raise InvalidUploadFile()

    key = generated_document_key(purpose, uuid4())
    _put_new_document(storage, key, content, PDF_MEDIA_TYPE)
    return StoredDocument(key, PDF_MEDIA_TYPE, len(content))


def _put_new_document(storage: ObjectStorageABC, key: str, content: bytes, content_type: str) -> None:
    try:
        storage.put(key, content, content_type)
    except ObjectStorageUnavailable:
        try:
            storage.delete(key)
        except ObjectStorageUnavailable:
            logger.warning("Не удалось удалить объект после сбоя записи %s", key)
        raise
