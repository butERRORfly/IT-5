from datetime import datetime
from uuid import UUID

from sqlalchemy import RowMapping
from sqlalchemy.orm import Session

from backend.src.application.ports.registration_request_repository import RegistrationRequestRepositoryABC
from backend.src.domain.registration_request import (
    RegistrationDocument,
    RegistrationDocumentType,
    RegistrationRequest,
    RegistrationRequestState,
    RegistrationRequestStatus,
    normalize_document_number,
)
from backend.src.infrastructure.database.models.registration_document import (
    RegistrationDocument as RegistrationDocumentModel,
)
from backend.src.infrastructure.database.models.registration_request import (
    RegistrationRequest as RegistrationRequestModel,
)
from backend.src.infrastructure.database.statements.registration_request import (
    count_owned_registration_requests_statement,
    latest_registration_request_statement,
    list_owned_registration_requests_statement,
    list_registration_requests_statement,
    owned_registration_request_statement,
    pending_registration_exists_statement,
    registration_document_lock_statement,
    registration_document_statement,
    registration_documents_statement,
    registration_documents_in_use_statement,
    registration_request_exists_statement,
    registration_request_state_statement,
    review_pending_registration_request_statement,
)
from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher


class PostgresRegistrationRequestRepository(RegistrationRequestRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, registration_request: RegistrationRequest) -> None:
        self._session.add(
            RegistrationRequestModel(
                id=registration_request.id,
                user_id=registration_request.user_id,
                full_name=registration_request.full_name,
                passport_number=registration_request.passport_number,
                driver_license=registration_request.driver_license,
                phone=registration_request.phone,
                status=registration_request.status.value,
                submitted_at=registration_request.submitted_at,
                documents=[
                    RegistrationDocumentModel(
                        id=document.id,
                        document_type=document.document_type.value,
                        file_url=document.file_url,
                        uploaded_at=document.uploaded_at,
                    )
                    for document in registration_request.documents
                ],
            )
        )

    def has_pending(self, user_id: UUID) -> bool:
        statement = pending_registration_exists_statement(user_id)
        return self._session.execute(statement).scalar_one()

    def has_documents_from_another_user(
            self, user_id: UUID, passport_number: str, driver_license: str, *, lock: bool = False,
    ) -> bool:
        cipher = get_passport_cipher()
        passport_fingerprint = cipher.fingerprint(normalize_document_number(passport_number))
        driver_license = normalize_document_number(driver_license)
        if lock:
            license_fingerprint = cipher.fingerprint(f"driver_license:{driver_license}")
            keys = sorted({
                int.from_bytes(fingerprint[:8], byteorder="big", signed=True)
                for fingerprint in (passport_fingerprint, license_fingerprint)
            })
            # Порядок блокировок одинаков для заявок с пересекающимися реквизитами.
            for key in keys:
                self._session.execute(registration_document_lock_statement(key))

        statement = registration_documents_in_use_statement(user_id, passport_fingerprint, driver_license)
        return self._session.execute(statement).scalar_one()

    def exists(self, request_id: UUID) -> bool:
        statement = registration_request_exists_statement(request_id)
        return self._session.execute(statement).scalar_one()

    def list_by_status(
            self, status: RegistrationRequestStatus, limit: int, offset: int,
    ) -> list[RegistrationRequestState]:
        statement = list_registration_requests_statement(status, limit, offset)
        return [self._to_state(row) for row in self._session.execute(statement).mappings()]

    def get(self, request_id: UUID) -> RegistrationRequest | None:
        candidate = self._session.get(RegistrationRequestModel, request_id)
        return self._to_registration(candidate) if candidate is not None else None

    def get_owned(self, request_id: UUID, user_id: UUID) -> RegistrationRequest | None:
        statement = owned_registration_request_statement(request_id, user_id)
        candidate = self._session.scalars(statement).one_or_none()
        return self._to_registration(candidate) if candidate is not None else None

    def list_owned(self, user_id: UUID, limit: int, offset: int) -> list[RegistrationRequestState]:
        statement = list_owned_registration_requests_statement(user_id, limit, offset)
        return [self._to_state(row) for row in self._session.execute(statement).mappings()]

    def count_owned(self, user_id: UUID) -> int:
        statement = count_owned_registration_requests_statement(user_id)
        return self._session.scalars(statement).one()

    def get_state(self, request_id: UUID) -> RegistrationRequestState | None:
        statement = registration_request_state_statement(request_id)
        row = self._session.execute(statement).mappings().one_or_none()
        return self._to_state(row) if row is not None else None

    def latest_for_user(self, user_id: UUID) -> RegistrationRequestState | None:
        statement = latest_registration_request_statement(user_id)
        row = self._session.execute(statement).mappings().one_or_none()
        return self._to_state(row) if row is not None else None

    def list_owned_documents(self, request_id: UUID, user_id: UUID) -> list[RegistrationDocument]:
        statement = registration_documents_statement(request_id, owner_user_id=user_id)
        return [self._to_document(row) for row in self._session.scalars(statement)]

    def get_document(
            self, request_id: UUID, document_id: UUID, *, owner_user_id: UUID | None = None,
    ) -> RegistrationDocument | None:
        statement = registration_document_statement(request_id, document_id, owner_user_id=owner_user_id)
        document = self._session.scalars(statement).one_or_none()
        return self._to_document(document) if document is not None else None

    def review_pending(
            self,
            request_id: UUID,
            status: RegistrationRequestStatus,
            reviewer_id: UUID,
            reviewed_at: datetime,
            reason: str | None,
    ) -> bool:
        statement = review_pending_registration_request_statement(request_id, status, reviewer_id, reviewed_at, reason)
        return self._session.execute(statement).scalar_one_or_none() is not None

    @staticmethod
    def _to_state(row: RowMapping) -> RegistrationRequestState:
        return RegistrationRequestState(
            id=row.id,
            status=RegistrationRequestStatus(row.status),
            submitted_at=row.submitted_at,
            reviewed_at=row.reviewed_at,
            reviewed_by_user_id=row.reviewed_by_user_id,
            rejection_reason=row.rejection_reason,
        )

    @staticmethod
    def _to_document(document: RegistrationDocumentModel) -> RegistrationDocument:
        return RegistrationDocument(
            id=document.id,
            document_type=RegistrationDocumentType(document.document_type),
            file_url=document.file_url,
            uploaded_at=document.uploaded_at,
        )

    def _to_registration(self, candidate: RegistrationRequestModel) -> RegistrationRequest:
        return RegistrationRequest(
            id=candidate.id,
            user_id=candidate.user_id,
            full_name=candidate.full_name,
            passport_number=candidate.passport_number,
            driver_license=candidate.driver_license,
            phone=candidate.phone,
            status=RegistrationRequestStatus(candidate.status),
            submitted_at=candidate.submitted_at,
            documents=tuple(self._to_document(document) for document in candidate.documents),
            reviewed_at=candidate.reviewed_at,
            reviewed_by_user_id=candidate.reviewed_by_user_id,
            rejection_reason=candidate.rejection_reason,
        )
