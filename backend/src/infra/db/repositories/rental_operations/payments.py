from sqlalchemy.orm import Session

from src.infra.db.statements import payments
from src.modules.rental_operations.application.payment_records import (
    Payment,
    PaymentNotConfirmed,
    PaymentStatus,
    RentalPayments,
)


class PostgresRentalPayments(RentalPayments):
    """Use the caller's transaction for fixture-backed payments and receipt links."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_confirmed_payment(self, rental_id: int) -> Payment:
        row = self._session.execute(
            payments.select_confirmed_payment(), {"rental_id": rental_id},
        ).mappings().one_or_none()
        return self._payment(row)

    def attach_receipt(self, payment_id: int, file_key: str) -> Payment:
        row = self._session.execute(
            payments.attach_receipt(), {"payment_id": payment_id, "file_key": file_key},
        ).mappings().one_or_none()
        if row is None:
            row = self._session.execute(
                payments.select_payment_with_receipt(), {"payment_id": payment_id},
            ).mappings().one_or_none()
        return self._payment(row)

    @staticmethod
    def _payment(row) -> Payment:
        if row is None:
            raise PaymentNotConfirmed("Expected a confirmed payment")
        return Payment(
            id=row["id"], rental_id=row["rental_id"], amount=row["amount"],
            status=PaymentStatus(row["status"]), receipt_file_url=row["receipt_file_url"],
        )
