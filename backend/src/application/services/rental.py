import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.payment import PaymentAlreadyConfirmed, PaymentPending
from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPrice,
    InvalidRentalState,
    RentalAlreadySigned,
    RentalContractUnavailable,
    RentalNotFound,
    RentalRequestNotApproved,
    RentalRequestNotFound,
    ReservationConflict,
)
from backend.src.application.exceptions.upload import UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.ports.rental_contract_renderer import RentalContractRendererABC
from backend.src.application.services.client_access import get_accessible_rental
from backend.src.application.services.file_storage import PDF_MEDIA_TYPE, prepare_upload, upload_content_type
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.car import Car, CarStatus
from backend.src.domain.files import UploadPurpose
from backend.src.domain.payment import PaymentStatus
from backend.src.domain.rental import Rental, RentalContractDetails, RentalListFilters, RentalListItem, RentalStatus
from backend.src.domain.rental_request import RentalRequestStatus
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES, MAX_PRICE, CENT

logger = logging.getLogger(__name__)


class RentalService:
    def __init__(
            self, uow: UnitOfWorkABC, contract_renderer: RentalContractRendererABC,
    ) -> None:
        self._uow = uow
        self._contract_renderer = contract_renderer

    def create_draft(self, client_id: UUID, request_id: UUID) -> tuple[Rental, bool]:
        with self._uow as uow:
            request = uow.rental_requests.get_owned(request_id, client_id, for_update=True)
            if request is None:
                raise RentalRequestNotFound()
            existing = uow.rentals.get_by_request_id(request.id)
            if existing is not None:
                return existing, False
            if request.status is not RentalRequestStatus.APPROVED:
                raise RentalRequestNotApproved()

            rate = uow.fleet.get_daily_rate(request.car_id)
            if rate is None:
                raise CarNotFound()
            if not rate.is_finite() or not 0 <= rate <= MAX_PRICE:
                raise InvalidRentalPrice()

            total_cost = uow.rentals.calculate_cost(rate, request.requested_start_at, request.requested_end_at)
            if total_cost > MAX_PRICE:
                raise InvalidRentalPrice()

            rental_id = uuid4()
            rental = Rental(
                id=rental_id,
                request_id=request.id,
                client_id=request.client_id,
                car_id=request.car_id,
                pickup_location_id=request.pickup_location_id,
                return_location_id=request.return_location_id,
                contract_number=f"R-{rental_id.hex}",
                start_date=request.requested_start_at,
                end_date=request.requested_end_at,
                daily_rate_at_booking=rate.quantize(CENT),
                total_cost=total_cost.quantize(CENT),
                status=RentalStatus.DRAFT,
                created_at=datetime.now(UTC),
            )
            uow.rentals.add(rental)
            uow.commit()
            return rental, True

    def get(self, current: CurrentUserContext, rental_id: UUID) -> Rental:
        with self._uow as uow:
            return self._get_accessible_rental(uow, current, rental_id)

    def list_rentals(self, filters: RentalListFilters) -> tuple[list[RentalListItem], int]:
        with self._uow as uow:
            return uow.rentals.list_rentals(filters)

    def sign(
            self,
            current: CurrentUserContext,
            rental_id: UUID,
            upload_id: UUID,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> Rental:
        client_id = self._require_client_id(current)
        with self._uow as uow:
            original = self._get_rental(uow, rental_id, client_id)
            self._ensure_signable(original)

        storage = get_storage()
        prepared = prepare_upload(
            upload_id, current.user.id, UploadPurpose.SIGNED_CONTRACT, storage=storage,
        )

        linking = False
        try:
            with self._uow as uow:
                car = uow.fleet.get_car(original.car_id, for_update=True)
                rental = self._get_rental(uow, rental_id, client_id, for_update=True)
                self._ensure_signable(rental)
                if rental != original:
                    raise InvalidRentalState()
                if prepared.expires_at <= datetime.now(UTC):
                    raise UploadNotFound()

                reason = self._reservation_conflict(uow, rental, car)
                now = datetime.now(UTC)
                if prepared.expires_at <= now:
                    raise UploadNotFound()

                uow.set_actor_user_id(current.user.id)
                if reason is None:
                    uow.rentals.mark_reserved(rental.id, now, prepared.key)
                    linking = True
                else:
                    uow.set_rental_cancellation_reason(reason)
                    uow.rentals.mark_cancelled(rental.id)
                uow.commit()
        except Exception:
            if not linking or self._prepared_file_is_unlinked(rental_id, prepared.key):
                self._discard_prepared_file(storage, rental_id, prepared.key)
            raise

        if reason is not None:
            self._discard_prepared_file(storage, rental_id, prepared.key)
            raise ReservationConflict()
        return replace(rental, status=RentalStatus.RESERVED, signed_at=now)

    def cancel(self, current: CurrentUserContext, rental_id: UUID, reason: str) -> Rental:
        client_id = self._require_client_id(current)
        with self._uow as uow:
            original = self._get_rental(uow, rental_id, client_id)
            uow.fleet.get_car(original.car_id, for_update=True)
            rental = self._get_rental(uow, rental_id, client_id, for_update=True)
            if rental.status is RentalStatus.CANCELLED:
                return rental
            if rental.car_id != original.car_id:
                raise InvalidRentalState()
            if uow.payments.get_latest_by_status(rental.id, PaymentStatus.CONFIRMED, for_update=True):
                raise PaymentAlreadyConfirmed()
            if rental.status not in (RentalStatus.DRAFT, RentalStatus.RESERVED):
                raise InvalidRentalState()
            if uow.payments.get_latest_by_status(rental.id, PaymentStatus.PENDING, for_update=True):
                raise PaymentPending()

            uow.set_actor_user_id(current.user.id)
            uow.set_rental_cancellation_reason(reason)
            uow.rentals.mark_cancelled(rental.id)
            uow.commit()
            return replace(rental, status=RentalStatus.CANCELLED)

    @staticmethod
    def _ensure_signable(rental: Rental) -> None:
        if rental.signed_at is not None:
            raise RentalAlreadySigned()
        if rental.status is not RentalStatus.DRAFT:
            raise InvalidRentalState()

    @staticmethod
    def _reservation_conflict(uow: UnitOfWorkABC, rental: Rental, car: Car | None) -> str | None:
        if car is None or car.status is not CarStatus.AVAILABLE:
            return "Автомобиль недоступен для выдачи"
        if car.current_location_id != rental.pickup_location_id:
            return "Автомобиль не находится в согласованном пункте выдачи"
        if uow.rentals.has_overlap(
                rental.car_id, rental.start_date, rental.end_date, exclude_id=rental.id,
        ):
            return "Автомобиль уже забронирован на пересекающийся период"
        return None

    def _prepared_file_is_unlinked(self, rental_id: UUID, key: str) -> bool:
        try:
            with self._uow as uow:
                return uow.rentals.get_contract_file_key(rental_id, for_update=True) != key
        except Exception:
            logger.warning("Не удалось проверить сохранение подписанного файла договора %s", rental_id)
            return False

    @staticmethod
    def _discard_prepared_file(storage: ObjectStorageABC, rental_id: UUID, key: str) -> None:
        try:
            storage.delete(key)
        except ObjectStorageUnavailable:
            logger.warning("Не удалось удалить непривязанный файл договора %s", rental_id)

    def download_contract(
            self,
            current: CurrentUserContext,
            rental_id: UUID,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[str, bytes]:
        document: RentalContractDetails | str | None
        with self._uow as uow:
            rental = self._get_accessible_rental(uow, current, rental_id)
            if rental.status is RentalStatus.DRAFT:
                document = uow.rentals.get_contract_details(rental.id)
            else:
                document = uow.rentals.get_contract_file_key(rental.id)

        if not document:
            raise RentalContractUnavailable()
        if isinstance(document, str):
            try:
                storage = get_storage()
                metadata = storage.get_metadata(document)
                if metadata is None or not 0 < metadata.size_bytes <= MAX_DOCUMENT_BYTES:
                    raise RentalContractUnavailable()
                content = storage.get(document)
            except ObjectStorageUnavailable:
                raise ObjectStorageUnavailable() from None
        else:
            content = self._contract_renderer.render(rental, document)

        if upload_content_type(content, UploadPurpose.SIGNED_CONTRACT) != PDF_MEDIA_TYPE:
            raise RentalContractUnavailable()
        return rental.contract_number, content

    def _get_accessible_rental(
            self, uow: UnitOfWorkABC, current: CurrentUserContext, rental_id: UUID,
    ) -> Rental:
        return get_accessible_rental(uow, rental_id, current.client_id, current.roles)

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
