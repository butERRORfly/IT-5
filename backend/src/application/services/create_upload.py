from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.domain.registration_request import RegistrationDocumentType
from backend.src.infrastructure.constants.constants import UPLOAD_TTL
from backend.src.infrastructure.constants.s3_keys import upload_key


@dataclass(frozen=True)
class CreatedUpload:
    upload_id: UUID
    purpose: RegistrationDocumentType
    expires_at: datetime


class CreateUpload:
    def __init__(self, storage: ObjectStorageABC) -> None:
        self._storage = storage

    def execute(
            self,
            owner_user_id: UUID,
            purpose: RegistrationDocumentType,
            content: bytes,
            content_type: str,
    ) -> CreatedUpload:
        upload = CreatedUpload(uuid4(), purpose, datetime.now(UTC) + UPLOAD_TTL)
        self._storage.put(
            upload_key(upload.upload_id),
            content,
            content_type,
            metadata={
                "owner-user-id": str(owner_user_id),
                "purpose": purpose.value,
                "expires-at": upload.expires_at.isoformat(),
            },
        )
        return upload
