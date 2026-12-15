from uuid import UUID

from sqlalchemy.orm import Session

from backend.src.application.ports.payment_repository import PaymentRepositoryABC
from backend.src.domain.payment import Payment, PaymentMethod, PaymentStatus
from backend.src.infrastructure.database.models.payment import Payment as PaymentModel
from backend.src.infrastructure.database.statements.payment import (
    payment_by_id_statement,
    payment_by_status_statement,
    payment_history_statement,
)


class PostgresPaymentRepository(PaymentRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, payment: Payment) -> None:
        self._session.add(PaymentModel(
            id=payment.id,
            rental_id=payment.rental_id,
            amount=payment.amount,
            payment_method=payment.payment_method.value,
            status=payment.status.value,
            created_at=payment.created_at,
        ))

    def get_by_id(
            self, payment_id: UUID, *, rental_id: UUID | None = None, for_update: bool = False,
    ) -> Payment | None:
        statement = payment_by_id_statement(payment_id, rental_id=rental_id, for_update=for_update)
        row = self._session.scalars(statement).one_or_none()
        return self._to_payment(row) if row is not None else None

    def get_latest_by_status(
            self, rental_id: UUID, status: PaymentStatus, *, for_update: bool = False,
    ) -> Payment | None:
        statement = payment_by_status_statement(rental_id, status, for_update=for_update)
        row = self._session.scalars(statement).one_or_none()
        return self._to_payment(row) if row is not None else None

    def list_for_rental(self, rental_id: UUID) -> list[Payment]:
        return [self._to_payment(row) for row in self._session.scalars(payment_history_statement(rental_id))]

    def save_result(self, payment: Payment) -> None:
        row = self._session.get_one(PaymentModel, payment.id)
        row.status = payment.status.value
        row.external_transaction_id = payment.external_transaction_id
        row.confirmed_at = payment.confirmed_at

    def attach_receipt(self, payment_id: UUID, file_key: str) -> None:
        self._session.get_one(PaymentModel, payment_id).receipt_file_url = file_key

    @staticmethod
    def _to_payment(row: PaymentModel) -> Payment:
        return Payment(
            id=row.id,
            rental_id=row.rental_id,
            amount=row.amount,
            payment_method=PaymentMethod(row.payment_method),
            status=PaymentStatus(row.status),
            created_at=row.created_at,
            external_transaction_id=row.external_transaction_id,
            confirmed_at=row.confirmed_at,
            receipt_file_url=row.receipt_file_url,
        )
