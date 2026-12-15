from uuid import UUID

from sqlalchemy import Select, select

from backend.src.domain.payment import PaymentStatus
from backend.src.infrastructure.database.models.payment import Payment


def payment_by_id_statement(
        payment_id: UUID, *, rental_id: UUID | None = None, for_update: bool = False,
) -> Select[Payment]:
    statement = select(Payment).where(Payment.id == payment_id)
    if rental_id is not None:
        statement = statement.where(Payment.rental_id == rental_id)
    if for_update:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return statement


def payment_by_status_statement(
        rental_id: UUID, status: PaymentStatus, *, for_update: bool = False,
) -> Select[Payment]:
    statement = (
        select(Payment)
        .where(Payment.rental_id == rental_id, Payment.status == status.value)
        .order_by(Payment.created_at.desc(), Payment.id.desc())
        .limit(1)
    )
    if for_update:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return statement


def payment_history_statement(rental_id: UUID) -> Select[Payment]:
    return (
        select(Payment)
        .where(Payment.rental_id == rental_id)
        .order_by(Payment.created_at.desc(), Payment.id.desc())
    )
