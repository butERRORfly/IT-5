from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.validate_upload import upload_expires_at
from backend.src.infrastructure.constants.s3_keys import UPLOAD_PREFIX, upload_key


def cleanup_expired_uploads(storage: ObjectStorageABC) -> int:
    now = datetime.now(UTC)
    removed = 0
    for key in storage.list_keys(UPLOAD_PREFIX):
        try:
            upload_id = UUID(key.removeprefix(UPLOAD_PREFIX))
        except ValueError:
            continue
        if key != upload_key(upload_id):
            continue

        metadata = storage.get_metadata(key)
        if metadata is None:
            continue
        expires_at = upload_expires_at(metadata.attributes)
        if expires_at is not None and expires_at <= now:
            storage.delete(key)
            removed += 1
    return removed
