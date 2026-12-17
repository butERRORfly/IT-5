import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.payment import PaymentReceiptConflict
from backend.src.application.exceptions.rental_operation import (
    RentalDiscrepanciesUnresolved,
    RentalPaymentNotConfirmed,
    RentalReceiptNotFound,
    RentalResolutionNoteRequired,
    RentalReturnNotRecorded,
)
from backend.src.application.exceptions.rental_request import CarNotFound, InvalidRentalState, RentalNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.ports.payment_receipt_renderer import PaymentReceiptRendererABC
from backend.src.application.services.client_access import get_accessible_rental
from backend.src.application.services.file_storage import PDF_MEDIA_TYPE, store_generated_document
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import attach_receipt, get_confirmed_payment, get_rental_receipt_key
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.car import CarStatus
from backend.src.domain.files import GeneratedDocumentPurpose
from backend.src.domain.fleet import CarInspectionResult
from backend.src.domain.inspection import Inspection, InspectionType
from backend.src.domain.payment import Payment
from backend.src.domain.rental import Rental, RentalStatus
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES

logger = logging.getLogger(__name__)


class RentalClosingService:
    def __init__(self, uow: UnitOfWorkABC, receipt_renderer: PaymentReceiptRendererABC) -> None:
        self._uow = uow
        self._receipt_renderer = receipt_renderer

    def close(
            self, actor: UUID, rental_id: UUID, discrepancies_resolved: bool, resolution_note: str | None,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[Rental, CarStatus]:
        note = resolution_note.strip() if resolution_note is not None else None
        with self._uow as uow:
            original = self._get_rental(uow, rental_id)
            if original.status is RentalStatus.COMPLETED:
                car = uow.fleet.get_car(original.car_id)
                if car is None:
                    raise CarNotFound()
                self._require_receipt(uow, original)
                return original, car.status
            payment, inspection = self._check_closable(uow, original, discrepancies_resolved, note)

        storage = get_storage()
        content = self._receipt_renderer.render(original, payment)
        receipt = store_generated_document(content, GeneratedDocumentPurpose.PAYMENT_RECEIPT, storage=storage)
        committing = False
        try:
            with self._uow as uow:
                car = uow.fleet.get_car(original.car_id, for_update=True)
                rental = self._get_rental(uow, rental_id, for_update=True)
                if rental.car_id != original.car_id:
                    raise InvalidRentalState()
                if car is None:
                    raise CarNotFound()
                if rental.status is RentalStatus.COMPLETED:
                    self._require_receipt(uow, rental, for_update=True)
                    return rental, car.status

                current_payment, current_inspection = self._check_closable(
                    uow, rental, discrepancies_resolved, note, for_update=True,
                )
                if (rental, current_payment, current_inspection) != (original, payment, inspection):
                    raise InvalidRentalState()

                closed_at = datetime.now(UTC)
                uow.set_actor_user_id(actor)
                uow.set_rental_resolution_note(note)
                attach_receipt(uow, payment.id, receipt.key)
                uow.rentals.mark_completed(rental.id, closed_at)
                committing = True
                uow.commit()
                return replace(rental, status=RentalStatus.COMPLETED, closed_at=closed_at), car.status
        except Exception:
            if committing and self._receipt_is_unlinked(original, payment.id, receipt.key):
                self._discard_receipt(storage, receipt.key)
            raise
        finally:
            if not committing:
                self._discard_receipt(storage, receipt.key)

    def download(
            self, current: CurrentUserContext, rental_id: UUID, get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[str, bytes]:
        with self._uow as uow:
            rental = get_accessible_rental(uow, rental_id, current.client_id, current.roles)
            key = self._require_receipt(uow, rental)

        storage = get_storage()
        metadata = storage.get_metadata(key)
        if metadata is None:
            raise RentalReceiptNotFound()
        if metadata.content_type != PDF_MEDIA_TYPE or not 0 < metadata.size_bytes <= MAX_DOCUMENT_BYTES:
            raise ObjectStorageUnavailable()
        content = storage.get(key)
        if len(content) != metadata.size_bytes or not content.startswith(b"%PDF-"):
            raise ObjectStorageUnavailable()
        return rental.contract_number, content

    @staticmethod
    def _get_rental(uow: UnitOfWorkABC, rental_id: UUID, *, for_update: bool = False) -> Rental:
        rental = uow.rentals.get_by_id(rental_id, for_update=for_update)
        if rental is None:
            raise RentalNotFound()
        return rental

    @staticmethod
    def _require_receipt(uow: UnitOfWorkABC, rental: Rental, *, for_update: bool = False) -> str:
        key = get_rental_receipt_key(uow, rental, for_update=for_update)
        if key is None:
            raise RentalReceiptNotFound()
        return key

    @staticmethod
    def _check_closable(
            uow: UnitOfWorkABC, rental: Rental, discrepancies_resolved: bool, note: str | None,
            *, for_update: bool = False,
    ) -> tuple[Payment, Inspection | None]:
        if rental.status is not RentalStatus.ACTIVE or rental.closed_at is not None:
            raise InvalidRentalState()
        returned_at = rental.actual_return_at
        if returned_at is None:
            raise RentalReturnNotRecorded()
        if returned_at > datetime.now(UTC):
            raise InvalidRentalState()
        if not discrepancies_resolved:
            raise RentalDiscrepanciesUnresolved()

        inspection = uow.inspections.get_stage(rental.id, InspectionType.RETURN, returned_at)
        if inspection is None and uow.inspections.has_stage(rental.id, InspectionType.RETURN):
            raise InvalidRentalState()
        if not note and (
            rental.actual_return_location_id != rental.return_location_id
            or returned_at > rental.end_date
            or (inspection is not None and inspection.result is not CarInspectionResult.PASSED)
        ):
            raise RentalResolutionNoteRequired()

        payment = get_confirmed_payment(uow, rental.id, for_update=for_update)
        if payment is None or payment.amount != rental.total_cost:
            raise RentalPaymentNotConfirmed()
        if payment.receipt_file_url is not None:
            raise PaymentReceiptConflict()
        return payment, inspection

    def _receipt_is_unlinked(self, rental: Rental, payment_id: UUID, key: str) -> bool:
        try:
            with self._uow as uow:
                # Wait for the closing transaction before checking this attempt's file.
                uow.fleet.get_car(rental.car_id, for_update=True)
                self._get_rental(uow, rental.id, for_update=True)
                payment = uow.payments.get_by_id(payment_id, rental_id=rental.id, for_update=True)
                return payment is None or payment.receipt_file_url != key
        except Exception:
            logger.warning("Не удалось проверить сохранение квитанции по договору %s", rental.id)
            return False

    @staticmethod
    def _discard_receipt(storage: ObjectStorageABC, key: str) -> None:
        try:
            storage.delete(key)
        except ObjectStorageUnavailable:
            logger.warning("Не удалось удалить непривязанную квитанцию %s", key)
