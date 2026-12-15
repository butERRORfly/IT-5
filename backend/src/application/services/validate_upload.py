from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.exceptions.upload import UploadNotFound, UploadPurposeMismatch
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.domain.registration_request import RegistrationDocumentType
from backend.src.infrastructure.constants.s3_keys import upload_key


@dataclass(frozen=True)
class ValidatedUpload:
    key: str
    content_type: str
    size_bytes: int
    expires_at: datetime


def validate_upload(
        upload_id: UUID,
        user_id: UUID,
        purpose: RegistrationDocumentType,
        *,
        storage: ObjectStorageABC,
) -> ValidatedUpload:
    key = upload_key(upload_id)
    metadata = storage.get_metadata(key)
    if metadata is None or metadata.attributes.get("owner-user-id") != str(user_id):
        raise UploadNotFound()

    expires_at = upload_expires_at(metadata.attributes)
    if expires_at is None or expires_at <= datetime.now(UTC):
        raise UploadNotFound()
    if metadata.attributes.get("purpose") != purpose.value:
        raise UploadPurposeMismatch()

    return ValidatedUpload(
        key=key,
        content_type=metadata.content_type,
        size_bytes=metadata.size_bytes,
        expires_at=expires_at,
    )


def upload_expires_at(attributes: dict[str, str]) -> datetime | None:
    try:
        expires_at = datetime.fromisoformat(attributes["expires-at"])
    except (KeyError, ValueError):
        return None
    return expires_at if expires_at.tzinfo is not None else None
