import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.src.application.exceptions.fleet import InvalidCarState
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.rental_operation import (
    InspectionDocumentNotFound,
    InvalidRentalEventTime,
    PickupAlreadyRecorded,
    PickupIdentityNotVerified,
    PickupInspectionFailed,
    PickupLocationMismatch,
    RentalPaymentNotConfirmed,
)
from backend.src.application.exceptions.rental_request import CarNotFound, InvalidRentalState, RentalNotFound
from backend.src.application.exceptions.upload import UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.client_access import get_accessible_rental
from backend.src.application.services.file_storage import PreparedUpload, prepare_upload, upload_content_type
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import get_confirmed_payment
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.car import Car, CarStatus
from backend.src.domain.files import UploadPurpose
from backend.src.domain.fleet import CarInspectionResult
from backend.src.domain.inspection import Inspection, InspectionDocuments, InspectionPhoto, InspectionType
from backend.src.domain.rental import Rental, RentalStatus
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Pickup:
    occurred_at: datetime
    mileage: int
    condition_description: str
    result: CarInspectionResult
    identity_verified: bool
    act_upload_id: UUID
    photo_upload_ids: list[UUID]


class RentalOperationService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def pickup(
            self, actor: UUID, rental_id: UUID, command: Pickup, get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[Rental, CarStatus, InspectionDocuments]:
        with self._uow as uow:
            original = self._get_rental(uow, rental_id)
            car = uow.fleet.get_car(original.car_id)
            self._check_pickup(uow, original, car, command)

        storage = get_storage()
        inspection_id = uuid4()
        prepared: list[PreparedUpload] = []
        committing = False
        try:
            prepared.append(prepare_upload(command.act_upload_id, actor, UploadPurpose.INSPECTION_ACT, storage=storage))
            for photo_id in command.photo_upload_ids:
                prepared.append(prepare_upload(photo_id, actor, UploadPurpose.INSPECTION_PHOTO, storage=storage))

            with self._uow as uow:
                car = uow.fleet.get_car(original.car_id, for_update=True)
                rental = self._get_rental(uow, rental_id, for_update=True)
                if rental.car_id != original.car_id:
                    raise InvalidRentalState()
                self._check_pickup(uow, rental, car, command, for_update=True)
                if rental != original:
                    raise InvalidRentalState()
                now = datetime.now(UTC)
                if any(document.expires_at <= now for document in prepared):
                    raise UploadNotFound()

                act, *photo_files = prepared
                inspection = Inspection(
                    inspection_id, rental.id, InspectionType.PICKUP, command.occurred_at,
                    command.mileage, command.condition_description, command.result, act.key,
                )
                photos = [InspectionPhoto(uuid4(), inspection.id, now, photo.key) for photo in photo_files]
                status = CarStatus.RENTED
                uow.set_actor_user_id(actor)
                uow.inspections.add(inspection, photos)
                uow.rentals.mark_picked_up(rental.id, command.occurred_at)
                uow.fleet.update_car(rental.car_id, {"status": status})
                committing = True
                uow.commit()
        except Exception:
            if not committing or self._pickup_files_are_unlinked(original, inspection_id, prepared[0].key):
                self._discard_files(storage, prepared)
            raise

        updated = replace(rental, status=RentalStatus.ACTIVE, actual_pickup_at=command.occurred_at)
        documents = InspectionDocuments(inspection.id, inspection.inspection_type, True, tuple(photo.id for photo in photos))
        return updated, status, documents

    def get_details(self, current: CurrentUserContext, rental_id: UUID) -> tuple[Rental, list[InspectionDocuments]]:
        with self._uow as uow:
            rental = get_accessible_rental(uow, rental_id, current.client_id, current.roles)
            return rental, uow.inspections.list_documents(rental.id)

    def download(
            self, current: CurrentUserContext, rental_id: UUID, inspection_id: UUID,
            get_storage: Callable[[], ObjectStorageABC], *, photo_id: UUID | None = None,
    ) -> bytes:
        with self._uow as uow:
            get_accessible_rental(uow, rental_id, current.client_id, current.roles)
            if photo_id is None:
                key = uow.inspections.get_act_key(rental_id, inspection_id)
                purpose = UploadPurpose.INSPECTION_ACT
            else:
                key = uow.inspections.get_photo_key(rental_id, inspection_id, photo_id)
                purpose = UploadPurpose.INSPECTION_PHOTO

        if key is None:
            raise InspectionDocumentNotFound()
        storage = get_storage()
        metadata = storage.get_metadata(key)
        if metadata is None:
            raise InspectionDocumentNotFound()
        if not 0 < metadata.size_bytes <= MAX_DOCUMENT_BYTES:
            raise ObjectStorageUnavailable()
        content = storage.get(key)
        if len(content) != metadata.size_bytes or upload_content_type(content, purpose) != metadata.content_type:
            raise ObjectStorageUnavailable()
        return content

    @staticmethod
    def _get_rental(uow: UnitOfWorkABC, rental_id: UUID, *, for_update: bool = False) -> Rental:
        rental = uow.rentals.get_by_id(rental_id, for_update=for_update)
        if rental is None:
            raise RentalNotFound()
        return rental

    @staticmethod
    def _check_pickup(
            uow: UnitOfWorkABC, rental: Rental, car: Car | None, command: Pickup, *, for_update: bool = False,
    ) -> None:
        if rental.actual_pickup_at is not None or uow.inspections.has_stage(rental.id, InspectionType.PICKUP):
            raise PickupAlreadyRecorded()
        if rental.status is not RentalStatus.CONFIRMED:
            raise InvalidRentalState()
        if not command.identity_verified:
            raise PickupIdentityNotVerified()
        if command.result is not CarInspectionResult.PASSED:
            raise PickupInspectionFailed()
        if not (rental.signed_at or rental.created_at) <= command.occurred_at <= datetime.now(UTC):
            raise InvalidRentalEventTime()
        if car is None:
            raise CarNotFound()
        if car.status is not CarStatus.AVAILABLE:
            raise InvalidCarState()
        if car.current_location_id != rental.pickup_location_id:
            raise PickupLocationMismatch()
        payment = get_confirmed_payment(uow, rental.id, for_update=for_update)
        if payment is None or payment.amount != rental.total_cost:
            raise RentalPaymentNotConfirmed()

    def _pickup_files_are_unlinked(self, rental: Rental, inspection_id: UUID, act_key: str) -> bool:
        try:
            with self._uow as uow:
                # Wait for any in-flight commit before checking this attempt's unique file keys.
                uow.fleet.get_car(rental.car_id, for_update=True)
                self._get_rental(uow, rental.id, for_update=True)
                return uow.inspections.get_act_key(rental.id, inspection_id) != act_key
        except Exception:
            logger.warning("Не удалось проверить сохранение вложений осмотра %s", inspection_id)
            return False

    @staticmethod
    def _discard_files(storage: ObjectStorageABC, prepared: list[PreparedUpload]) -> None:
        for document in prepared:
            try:
                storage.delete(document.key)
            except ObjectStorageUnavailable:
                logger.warning("Не удалось удалить непривязанное вложение осмотра %s", document.key)
