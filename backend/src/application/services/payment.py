import logging
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.src.application.exceptions.payment import (
    ExternalPaymentAlreadyUsed,
    PaymentAlreadyConfirmed,
    PaymentNotFound,
    PaymentProviderUnavailable,
    PaymentReceiptConflict,
)
from backend.src.application.exceptions.rental_request import (
    ClientApprovalRequired,
    InvalidRentalState,
    RentalNotFound,
)
from backend.src.application.ports.payment_provider import PaymentOrder, PaymentProviderABC, PaymentResult
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.payment import Payment, PaymentMethod, PaymentStatus
from backend.src.domain.rental import Rental, RentalStatus
from backend.src.infrastructure.constants.constants import CENT, MAX_PRICE

logger = logging.getLogger(__name__)


class PaymentService:
    def __init__(self, uow: UnitOfWorkABC, provider: PaymentProviderABC) -> None:
        self._uow = uow
        self._provider = provider

    def create(
            self, current: CurrentUserContext, rental_id: UUID, payment_method: PaymentMethod,
    ) -> tuple[Payment, bool]:
        client_id = self._require_client_id(current)
        with self._uow as uow:
            rental = self._get_locked_rental(uow, rental_id, client_id)
            if uow.payments.get_latest_by_status(rental.id, PaymentStatus.CONFIRMED, for_update=True):
                raise PaymentAlreadyConfirmed()
            if rental.status is not RentalStatus.RESERVED:
                raise InvalidRentalState()

            pending = uow.payments.get_latest_by_status(rental.id, PaymentStatus.PENDING, for_update=True)
            if pending is not None:
                return pending, False

            amount = rental.total_cost
            if not amount.is_finite() or not 0 <= amount <= MAX_PRICE:
                raise InvalidRentalState()
            payment = Payment(
                id=uuid4(),
                rental_id=rental.id,
                amount=amount.quantize(CENT),
                payment_method=payment_method,
                status=PaymentStatus.PENDING,
                created_at=datetime.now(UTC),
            )
            uow.set_actor_user_id(current.user.id)
            uow.payments.add(payment)
            uow.commit()

        return self._request_result(current, client_id, payment), True

    def history(self, current: CurrentUserContext, rental_id: UUID) -> list[Payment]:
        client_id = None if "admin" in current.roles else self._require_client_id(current)
        with self._uow as uow:
            self._get_rental(uow, rental_id, client_id)
            return uow.payments.list_for_rental(rental_id)

    def reconcile(self, current: CurrentUserContext, rental_id: UUID, payment_id: UUID) -> Payment:
        client_id = self._require_client_id(current)
        with self._uow as uow:
            rental = self._get_rental(uow, rental_id, client_id)
            payment = self._get_payment(uow, rental_id, payment_id)
            if payment.status is not PaymentStatus.PENDING:
                return payment
            if rental.status is not RentalStatus.RESERVED:
                raise InvalidRentalState()

        return self._request_result(current, client_id, payment, reconcile=True)

    def _request_result(
            self, current: CurrentUserContext, client_id: UUID, payment: Payment, *, reconcile: bool = False,
    ) -> Payment:
        order = self._order(payment)
        try:
            result = self._provider.get_result(payment.id) if reconcile else None
            if result is None:
                result = self._provider.submit(order)
        except PaymentProviderUnavailable:
            logger.warning("Результат оплаты неизвестен: payment_id=%s rental_id=%s", payment.id, payment.rental_id)
            return self._read_payment(client_id, payment)

        try:
            return self._apply_result(current.user.id, client_id, payment, result)
        except ExternalPaymentAlreadyUsed:
            logger.warning("Повтор внешнего ID оплаты: payment_id=%s rental_id=%s", payment.id, payment.rental_id)
            return self._read_payment(client_id, payment)

    def _apply_result(
            self, user_id: UUID, client_id: UUID, expected: Payment, result: PaymentResult,
    ) -> Payment:
        with self._uow as uow:
            rental = self._get_locked_rental(uow, expected.rental_id, client_id)
            payment = self._get_payment(uow, rental.id, expected.id, for_update=True)
            if (
                result.order != self._order(payment)
                or result.status not in (PaymentStatus.CONFIRMED, PaymentStatus.FAILED)
                or (result.status is PaymentStatus.CONFIRMED and not result.external_transaction_id)
                or (
                    payment.external_transaction_id is not None
                    and payment.external_transaction_id != result.external_transaction_id
                )
            ):
                self._log_conflict(payment)
                return payment
            if payment.status is not PaymentStatus.PENDING:
                if (
                    payment.status is not result.status
                    or payment.external_transaction_id != result.external_transaction_id
                ):
                    self._log_conflict(payment)
                return payment
            if rental.status is not RentalStatus.RESERVED or payment.amount != rental.total_cost:
                self._log_conflict(payment)
                return payment

            uow.set_actor_user_id(user_id)
            confirmed_at = None
            if result.status is PaymentStatus.CONFIRMED:
                confirmed_at = datetime.now(UTC)
                uow.rentals.mark_confirmed(rental.id)
            updated = replace(
                payment,
                status=result.status,
                external_transaction_id=result.external_transaction_id,
                confirmed_at=confirmed_at,
            )
            uow.payments.save_result(updated)
            uow.commit()
            return updated

    def _read_payment(self, client_id: UUID, payment: Payment) -> Payment:
        with self._uow as uow:
            self._get_rental(uow, payment.rental_id, client_id)
            return self._get_payment(uow, payment.rental_id, payment.id)

    @staticmethod
    def _order(payment: Payment) -> PaymentOrder:
        return PaymentOrder(payment.id, payment.rental_id, payment.amount, payment.payment_method)

    @staticmethod
    def _log_conflict(payment: Payment) -> None:
        logger.warning("Противоречивый результат оплаты: payment_id=%s rental_id=%s", payment.id, payment.rental_id)

    @staticmethod
    def _require_client_id(current: CurrentUserContext) -> UUID:
        if current.client_id is None:
            raise ClientApprovalRequired()
        return current.client_id

    @staticmethod
    def _get_rental(
            uow: UnitOfWorkABC, rental_id: UUID, client_id: UUID | None, *, for_update: bool = False,
    ) -> Rental:
        rental = uow.rentals.get_by_id(rental_id, client_id=client_id, for_update=for_update)
        if rental is None:
            raise RentalNotFound()
        return rental

    def _get_locked_rental(self, uow: UnitOfWorkABC, rental_id: UUID, client_id: UUID) -> Rental:
        original = self._get_rental(uow, rental_id, client_id)
        uow.fleet.get_car(original.car_id, for_update=True)
        rental = self._get_rental(uow, rental_id, client_id, for_update=True)
        if rental.car_id != original.car_id:
            raise InvalidRentalState()
        return rental

    @staticmethod
    def _get_payment(
            uow: UnitOfWorkABC, rental_id: UUID, payment_id: UUID, *, for_update: bool = False,
    ) -> Payment:
        payment = uow.payments.get_by_id(payment_id, rental_id=rental_id, for_update=for_update)
        if payment is None:
            raise PaymentNotFound()
        return payment


def get_confirmed_payment(uow: UnitOfWorkABC, rental_id: UUID, *, for_update: bool = False) -> Payment | None:
    return uow.payments.get_latest_by_status(rental_id, PaymentStatus.CONFIRMED, for_update=for_update)


def get_rental_receipt_key(uow: UnitOfWorkABC, rental: Rental, *, for_update: bool = False) -> str | None:
    if rental.status is not RentalStatus.COMPLETED or rental.closed_at is None:
        return None
    payment = get_confirmed_payment(uow, rental.id, for_update=for_update)
    if payment is None or payment.amount != rental.total_cost:
        return None
    return payment.receipt_file_url or None


def attach_receipt(uow: UnitOfWorkABC, payment_id: UUID, file_key: str) -> Payment:
    """Attach within the caller's transaction after locking the car and rental."""
    payment = uow.payments.get_by_id(payment_id, for_update=True)
    if payment is None:
        raise PaymentNotFound()
    if payment.status is not PaymentStatus.CONFIRMED or not file_key.strip():
        raise PaymentReceiptConflict()
    if payment.receipt_file_url == file_key:
        return payment
    if payment.receipt_file_url is not None:
        raise PaymentReceiptConflict()
    uow.payments.attach_receipt(payment_id, file_key)
    return replace(payment, receipt_file_url=file_key)
