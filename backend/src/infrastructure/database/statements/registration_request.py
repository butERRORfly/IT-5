from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, func, or_, select, update
from sqlalchemy.sql.dml import ReturningUpdate

from backend.src.domain.registration_request import RegistrationRequestStatus
from backend.src.infrastructure.database.models.registration_document import RegistrationDocument
from backend.src.infrastructure.database.models.registration_request import RegistrationRequest

_RegistrationStateSelect = Select[UUID, str, datetime, datetime | None, UUID | None, str | None]

_STATES = select(
    RegistrationRequest.id,
    RegistrationRequest.status,
    RegistrationRequest.submitted_at,
    RegistrationRequest.reviewed_at,
    RegistrationRequest.reviewed_by_user_id,
    RegistrationRequest.rejection_reason,
)


def pending_registration_exists_statement(user_id: UUID) -> Select[bool]:
    pending = select(RegistrationRequest.id).where(
        RegistrationRequest.user_id == user_id,
        RegistrationRequest.status == RegistrationRequestStatus.PENDING.value,
    )
    return select(pending.exists())


def registration_request_exists_statement(request_id: UUID) -> Select[bool]:
    request = select(RegistrationRequest.id).where(RegistrationRequest.id == request_id)
    return select(request.exists())


def registration_documents_in_use_statement(
        user_id: UUID, passport_fingerprint: bytes, driver_license: str,
) -> Select[bool]:
    matching = select(RegistrationRequest.id).where(
        RegistrationRequest.user_id != user_id,
        or_(
            RegistrationRequest.passport_number_fingerprint == passport_fingerprint,
            RegistrationRequest.driver_license == driver_license,
        ),
    )
    return select(matching.exists())


def registration_document_lock_statement(key: int) -> Select[object]:
    return select(func.pg_advisory_xact_lock(key))


def list_registration_requests_statement(
        status: RegistrationRequestStatus, limit: int, offset: int,
) -> _RegistrationStateSelect:
    return (
        _STATES.where(RegistrationRequest.status == status.value)
        .order_by(RegistrationRequest.submitted_at, RegistrationRequest.id)
        .limit(limit)
        .offset(offset)
    )


def registration_request_state_statement(request_id: UUID) -> _RegistrationStateSelect:
    return _STATES.where(RegistrationRequest.id == request_id)


def latest_registration_request_statement(user_id: UUID) -> _RegistrationStateSelect:
    return _owned_registration_states(user_id).limit(1)


def list_owned_registration_requests_statement(user_id: UUID, limit: int, offset: int) -> _RegistrationStateSelect:
    return _owned_registration_states(user_id).limit(limit).offset(offset)


def count_owned_registration_requests_statement(user_id: UUID) -> Select[int]:
    return select(func.count(RegistrationRequest.id)).where(RegistrationRequest.user_id == user_id)


def owned_registration_request_statement(request_id: UUID, user_id: UUID) -> Select[RegistrationRequest]:
    return select(RegistrationRequest).where(
        RegistrationRequest.id == request_id,
        RegistrationRequest.user_id == user_id,
    )


def _owned_registration_states(user_id: UUID) -> _RegistrationStateSelect:
    return (
        _STATES.where(RegistrationRequest.user_id == user_id)
        .order_by(RegistrationRequest.submitted_at.desc(), RegistrationRequest.id.desc())
    )


def registration_documents_statement(
        request_id: UUID, *, owner_user_id: UUID | None = None,
) -> Select[RegistrationDocument]:
    statement = select(RegistrationDocument).where(RegistrationDocument.registration_request_id == request_id)
    if owner_user_id is not None:
        statement = statement.join(RegistrationRequest).where(RegistrationRequest.user_id == owner_user_id)
    return statement


def registration_document_statement(
        request_id: UUID, document_id: UUID, *, owner_user_id: UUID | None = None,
) -> Select[RegistrationDocument]:
    return registration_documents_statement(request_id, owner_user_id=owner_user_id).where(
        RegistrationDocument.id == document_id,
    )


def review_pending_registration_request_statement(
        request_id: UUID,
        status: RegistrationRequestStatus,
        reviewer_id: UUID,
        reviewed_at: datetime,
        reason: str | None,
) -> ReturningUpdate[UUID]:
    return (
        update(RegistrationRequest)
        .where(
            RegistrationRequest.id == request_id,
            RegistrationRequest.status == RegistrationRequestStatus.PENDING.value,
        )
        .values(
            status=status.value,
            reviewed_by_user_id=reviewer_id,
            reviewed_at=reviewed_at,
            rejection_reason=reason,
        )
        .returning(RegistrationRequest.id)
    )
