from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.exceptions.registration_request import (
    InvalidRegistrationDecision,
    InvalidRegistrationDocumentSet,
    RegistrationDecisionConflict,
    RegistrationDocumentNotFound,
    RegistrationRequestNotFound,
)
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.registration_request import (
    RegistrationDocument,
    RegistrationDocumentType,
    RegistrationRequest,
    RegistrationRequestState,
    RegistrationRequestStatus,
)


class RegistrationReviewService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def list_by_status(
            self, status: RegistrationRequestStatus, limit: int, offset: int,
    ) -> list[RegistrationRequestState]:
        with self._uow as uow:
            return uow.registration_requests.list_by_status(status, limit, offset)

    def latest_for_user(self, user_id: UUID) -> RegistrationRequestState | None:
        with self._uow as uow:
            return uow.registration_requests.latest_for_user(user_id)

    def get(self, request_id: UUID) -> RegistrationRequest:
        with self._uow as uow:
            return self._get_request(uow, request_id)

    def list_owned(
            self, user_id: UUID, page: int, page_size: int,
    ) -> tuple[list[RegistrationRequestState], int]:
        offset = (page - 1) * page_size
        with self._uow as uow:
            total = uow.registration_requests.count_owned(user_id)
            items = uow.registration_requests.list_owned(user_id, page_size, offset) if offset < total else []
            return items, total

    def get_owned(self, request_id: UUID, user_id: UUID) -> RegistrationRequest:
        with self._uow as uow:
            registration = uow.registration_requests.get_owned(request_id, user_id)
        if registration is None:
            raise RegistrationRequestNotFound()
        return registration

    def list_owned_documents(self, request_id: UUID, user_id: UUID) -> list[RegistrationDocument]:
        with self._uow as uow:
            return uow.registration_requests.list_owned_documents(request_id, user_id)

    def download_document(
            self,
            request_id: UUID,
            document_id: UUID,
            storage: ObjectStorageABC,
            *,
            owner_user_id: UUID | None = None,
    ) -> tuple[RegistrationDocument, bytes]:
        with self._uow as uow:
            document = uow.registration_requests.get_document(request_id, document_id, owner_user_id=owner_user_id)
        if document is None:
            raise RegistrationDocumentNotFound()
        return document, storage.get(document.file_url)

    def decide(
            self,
            request_id: UUID,
            reviewer_id: UUID,
            status: RegistrationRequestStatus,
            reason: str | None,
    ) -> RegistrationRequestState:
        reason = reason.strip() if reason is not None else None
        if status is RegistrationRequestStatus.REJECTED:
            if not reason or len(reason) > 500:
                raise InvalidRegistrationDecision()
        elif status is not RegistrationRequestStatus.APPROVED or reason is not None:
            raise InvalidRegistrationDecision()

        with self._uow as uow:
            uow.set_actor_user_id(reviewer_id)
            reviewed_at = datetime.now(UTC)
            changed = uow.registration_requests.review_pending(request_id, status, reviewer_id, reviewed_at, reason)
            state = uow.registration_requests.get_state(request_id)
            if state is None:
                raise RegistrationRequestNotFound()
            if not changed:
                if state.status is status and state.rejection_reason == reason:
                    return state
                raise RegistrationDecisionConflict()

            if status is RegistrationRequestStatus.APPROVED:
                registration = self._get_request(uow, request_id)
                if {document.document_type for document in registration.documents} != set(RegistrationDocumentType):
                    raise InvalidRegistrationDocumentSet()

                uow.users.assign_client_role(registration.user_id)
                uow.clients.add_from_registration(registration, reviewed_at)
            uow.commit()
            return state

    @staticmethod
    def _get_request(uow: UnitOfWorkABC, request_id: UUID) -> RegistrationRequest:
        registration = uow.registration_requests.get(request_id)
        if registration is None:
            raise RegistrationRequestNotFound()
        return registration
