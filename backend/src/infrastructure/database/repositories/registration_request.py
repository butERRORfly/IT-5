from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.application.ports.registration_request_repository import RegistrationRequestRepositoryABC
from backend.src.domain.registration_request import RegistrationRequest, RegistrationRequestStatus
from backend.src.infrastructure.database.models.registration_document import RegistrationDocument
from backend.src.infrastructure.database.models.registration_request import (
    RegistrationRequest as RegistrationRequestModel,
)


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
                    RegistrationDocument(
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
        pending = select(RegistrationRequestModel.id).where(
            RegistrationRequestModel.user_id == user_id,
            RegistrationRequestModel.status == RegistrationRequestStatus.PENDING.value,
        )
        return self._session.execute(select(pending.exists())).scalar_one()

    def exists(self, request_id: UUID) -> bool:
        request = select(RegistrationRequestModel.id).where(RegistrationRequestModel.id == request_id)
        return self._session.execute(select(request.exists())).scalar_one()
