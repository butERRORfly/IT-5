from dataclasses import replace

from src.modules.rental_operations.application.payment_records import (
    Payment,
    PaymentNotConfirmed,
    PaymentStatus,
    RentalPayments,
)


class RentalPaymentsMock(RentalPayments):
    """Explicit fixtures for isolated use-case tests, without a database."""

    def __init__(self, *payments: Payment) -> None:
        self._payments = {payment.id: payment for payment in payments}
        if len(self._payments) != len(payments):
            raise ValueError("Duplicate payment ID in fixtures")

    def get_confirmed_payment(self, rental_id: int) -> Payment:
        matching = [
            payment for payment in self._payments.values()
            if payment.rental_id == rental_id and payment.status == PaymentStatus.CONFIRMED
        ]
        if len(matching) != 1:
            raise PaymentNotConfirmed("Expected one confirmed attempt for the rental")
        return matching[0]

    def attach_receipt(self, payment_id: int, file_key: str) -> Payment:
        payment = self._payments.get(payment_id)
        if payment is None or payment.status != PaymentStatus.CONFIRMED:
            raise PaymentNotConfirmed("A receipt needs a confirmed payment")
        if payment.receipt_file_url is not None:
            return payment
        updated = replace(payment, receipt_file_url=file_key)
        self._payments[payment_id] = updated
        return updated
