import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.registration_request import (
    DuplicateRegistrationDocuments,
    InvalidRegistrationDocumentSet,
    RegistrationAlreadyApproved,
    RegistrationDocumentAlreadyUsed,
    RegistrationRequestPending,
)
from backend.src.application.exceptions.upload import UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.application.services.validate_upload import validate_upload
from backend.src.domain.registration_request import (
    RegistrationDocument,
    RegistrationDocumentType,
    RegistrationRequest,
)
from backend.src.infrastructure.constants.constants import DOCUMENT_SIGNATURES, MAX_DOCUMENT_BYTES
from backend.src.infrastructure.constants.s3_keys import registration_document_key

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RegistrationDocumentUpload:
    document_type: RegistrationDocumentType
    content: bytes = field(repr=False)
    content_type: str
    expires_at: datetime | None = None


@dataclass(frozen=True)
class RegistrationDocumentReference:
    document_type: RegistrationDocumentType
    upload_id: UUID


class SubmitRegistrationRequest:
    def __init__(self, uow: UnitOfWorkABC, storage: ObjectStorageABC) -> None:
        self._uow = uow
        self._storage = storage

    def execute(
            self,
            user_id: UUID,
            full_name: str,
            passport_number: str,
            driver_license: str,
            phone: str,
            uploads: tuple[RegistrationDocumentUpload | RegistrationDocumentReference, ...],
    ) -> RegistrationRequest:
        if len(uploads) != len(RegistrationDocumentType) or {
            upload.document_type for upload in uploads
        } != set(RegistrationDocumentType):
            raise InvalidRegistrationDocumentSet()
        files = tuple(
            self._read_upload(upload, user_id) if isinstance(upload, RegistrationDocumentReference) else upload
            for upload in uploads
        )
        if files[0].content == files[1].content:
            raise DuplicateRegistrationDocuments()

        with self._uow as uow:
            self._ensure_can_submit(uow, user_id, passport_number, driver_license)

        request_id = uuid4()
        keys: list[str] = []
        documents: list[RegistrationDocument] = []
        commit_started = False

        try:
            for upload in files:
                key = registration_document_key(request_id, upload.document_type)
                keys.append(key)
                self._storage.put(key, upload.content, upload.content_type)
                documents.append(
                    RegistrationDocument(
                        id=uuid4(),
                        document_type=upload.document_type,
                        file_url=key,
                        uploaded_at=datetime.now(timezone.utc),
                    )
                )

            registration_request = RegistrationRequest(
                id=request_id,
                user_id=user_id,
                full_name=full_name,
                passport_number=passport_number,
                driver_license=driver_license,
                phone=phone,
                submitted_at=datetime.now(timezone.utc),
                documents=tuple(documents),
            )
            with self._uow as uow:
                self._ensure_can_submit(uow, user_id, passport_number, driver_license, lock_documents=True)
                now = datetime.now(timezone.utc)
                if any(upload.expires_at is not None and upload.expires_at <= now for upload in files):
                    raise UploadNotFound()
                uow.registration_requests.add(registration_request)
                commit_started = True
                uow.commit()
        except Exception:
            if not commit_started or self._is_unpersisted(request_id):
                self._delete_files(keys)
            raise

        return registration_request

    def _read_upload(self, upload: RegistrationDocumentReference, user_id: UUID) -> RegistrationDocumentUpload:
        validated = validate_upload(upload.upload_id, user_id, upload.document_type, storage=self._storage)
        if not 0 < validated.size_bytes <= MAX_DOCUMENT_BYTES:
            raise ObjectStorageUnavailable()

        try:
            content = self._storage.get(validated.key)
        except ObjectStorageUnavailable:
            if validated.expires_at <= datetime.now(timezone.utc):
                raise UploadNotFound() from None
            raise
        if len(content) != validated.size_bytes or not any(
                content.startswith(signature) and content_type == validated.content_type
                for signature, content_type in DOCUMENT_SIGNATURES.items()
        ):
            raise ObjectStorageUnavailable()
        return RegistrationDocumentUpload(upload.document_type, content, validated.content_type, validated.expires_at)

    @staticmethod
    def _ensure_can_submit(
            uow: UnitOfWorkABC,
            user_id: UUID,
            passport_number: str,
            driver_license: str,
            *,
            lock_documents: bool = False,
    ) -> None:
        if uow.registration_requests.has_pending(user_id):
            raise RegistrationRequestPending()
        if uow.clients.get_approved_id(user_id) is not None:
            raise RegistrationAlreadyApproved()
        if uow.registration_requests.has_documents_from_another_user(
                user_id, passport_number, driver_license, lock=lock_documents,
        ):
            raise RegistrationDocumentAlreadyUsed()

    def _is_unpersisted(self, request_id: UUID) -> bool:
        try:
            with self._uow as uow:
                return not uow.registration_requests.exists(request_id)
        except Exception:
            logger.warning("Не удалось проверить сохранение анкеты %s", request_id)
            return False

    def _delete_files(self, keys: list[str]) -> None:
        for key in keys:
            try:
                self._storage.delete(key)
            except ObjectStorageUnavailable:
                logger.warning("Не удалось удалить объект анкеты %s", key)
