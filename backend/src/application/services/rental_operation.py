import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import ClassVar
from uuid import UUID, uuid4

from backend.src.application.exceptions.fleet import InvalidCarState
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.rental_operation import (
    InspectionDocumentNotFound,
    InvalidRentalEventTime,
    InvalidReturnEventTime,
    PickupAlreadyRecorded,
    PickupIdentityNotVerified,
    PickupInspectionFailed,
    PickupLocationMismatch,
    RentalPaymentNotConfirmed,
    ReturnAlreadyRecorded,
    ReturnMileageBelowPickup,
    ReturnPickupNotRecorded,
)
from backend.src.application.exceptions.rental_request import CarNotFound, InvalidRentalState, LocationNotFound, RentalNotFound
from backend.src.application.exceptions.upload import UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.client_access import get_accessible_rental
from backend.src.application.services.file_storage import PreparedUpload, prepare_upload, upload_content_type
from backend.src.application.services.get_current_user import CurrentUserContext
from backend.src.application.services.payment import get_confirmed_payment, get_rental_receipt_key
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.car import Car, CarStatus
from backend.src.domain.files import UploadPurpose
from backend.src.domain.fleet import CarInspectionResult
from backend.src.domain.inspection import Inspection, InspectionDocuments, InspectionPhoto, InspectionType
from backend.src.domain.rental import Rental, RentalStatus
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class InspectionCommand:
    inspection_type: ClassVar[InspectionType]
    occurred_at: datetime
    mileage: int
    condition_description: str
    result: CarInspectionResult
    act_upload_id: UUID
    photo_upload_ids: list[UUID]


@dataclass(frozen=True)
class Pickup(InspectionCommand):
    inspection_type = InspectionType.PICKUP
    identity_verified: bool


@dataclass(frozen=True)
class Return(InspectionCommand):
    inspection_type = InspectionType.RETURN
    actual_return_location_id: UUID


class RentalOperationService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def pickup(
            self, actor: UUID, rental_id: UUID, command: Pickup, get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[Rental, CarStatus, InspectionDocuments]:
        return self._record_inspection(actor, rental_id, command, get_storage)

    def return_car(
            self, actor: UUID, rental_id: UUID, command: Return, get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[Rental, CarStatus, InspectionDocuments]:
        return self._record_inspection(actor, rental_id, command, get_storage)

    def _record_inspection(
            self, actor: UUID, rental_id: UUID, command: Pickup | Return,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[Rental, CarStatus, InspectionDocuments]:
        with self._uow as uow:
            original = self._get_rental(uow, rental_id)
            car = uow.fleet.get_car(original.car_id)
            self._check_inspection(uow, original, car, command)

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
                self._check_inspection(uow, rental, car, command, for_update=True)
                if rental != original:
                    raise InvalidRentalState()
                now = datetime.now(UTC)
                if any(document.expires_at <= now for document in prepared):
                    raise UploadNotFound()

                act, *photo_files = prepared
                inspection = Inspection(
                    inspection_id, rental.id, command.inspection_type, command.occurred_at,
                    command.mileage, command.condition_description, command.result, act.key,
                )
                photos = [InspectionPhoto(uuid4(), inspection.id, now, photo.key) for photo in photo_files]
                uow.set_actor_user_id(actor)
                uow.inspections.add(inspection, photos)
                updated, status = self._apply_inspection(uow, rental, command)
                committing = True
                uow.commit()
        except Exception:
            if not committing or self._inspection_files_are_unlinked(original, inspection_id, prepared[0].key):
                self._discard_files(storage, prepared)
            raise

        documents = InspectionDocuments(inspection.id, inspection.inspection_type, True, tuple(photo.id for photo in photos))
        return updated, status, documents

    @staticmethod
    def _apply_inspection(
            uow: UnitOfWorkABC, rental: Rental, command: Pickup | Return,
    ) -> tuple[Rental, CarStatus]:
        if isinstance(command, Pickup):
            status = CarStatus.RENTED
            uow.rentals.mark_picked_up(rental.id, command.occurred_at)
            uow.fleet.update_car(rental.car_id, {"status": status})
            rental = replace(rental, status=RentalStatus.ACTIVE, actual_pickup_at=command.occurred_at)
        else:
            status = CarStatus.AVAILABLE if command.result is CarInspectionResult.PASSED else CarStatus.MAINTENANCE
            location_id = command.actual_return_location_id
            uow.rentals.mark_returned(rental.id, command.occurred_at, location_id)
            uow.fleet.update_car(rental.car_id, {"status": status, "current_location_id": location_id})
            rental = replace(rental, actual_return_at=command.occurred_at, actual_return_location_id=location_id)
        return rental, status

    def get_details(
            self, current: CurrentUserContext, rental_id: UUID,
    ) -> tuple[Rental, list[InspectionDocuments], bool]:
        with self._uow as uow:
            rental = get_accessible_rental(uow, rental_id, current.client_id, current.roles)
            has_receipt = get_rental_receipt_key(uow, rental) is not None
            return rental, uow.inspections.list_documents(rental.id), has_receipt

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

    def _check_inspection(
            self, uow: UnitOfWorkABC, rental: Rental, car: Car | None,
            command: Pickup | Return, *, for_update: bool = False,
    ) -> None:
        if isinstance(command, Pickup):
            self._check_pickup(uow, rental, car, command, for_update=for_update)
        else:
            self._check_return(uow, rental, car, command)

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

    @staticmethod
    def _check_return(uow: UnitOfWorkABC, rental: Rental, car: Car | None, command: Return) -> None:
        if rental.actual_return_at is not None or uow.inspections.has_stage(rental.id, InspectionType.RETURN):
            raise ReturnAlreadyRecorded()
        if rental.status is not RentalStatus.ACTIVE or rental.closed_at is not None:
            raise InvalidRentalState()
        picked_up_at = rental.actual_pickup_at
        if picked_up_at is None:
            raise ReturnPickupNotRecorded()
        pickup_inspection = uow.inspections.get_stage(rental.id, InspectionType.PICKUP, picked_up_at)
        if pickup_inspection is None:
            raise ReturnPickupNotRecorded()
        if not picked_up_at <= command.occurred_at <= datetime.now(UTC):
            raise InvalidReturnEventTime()
        if command.mileage < pickup_inspection.mileage:
            raise ReturnMileageBelowPickup()
        if car is None:
            raise CarNotFound()
        if car.status is not CarStatus.RENTED:
            raise InvalidCarState()
        if not uow.fleet.get_existing_location_ids({command.actual_return_location_id}):
            raise LocationNotFound("actual_return_location_id")

    def _inspection_files_are_unlinked(self, rental: Rental, inspection_id: UUID, act_key: str) -> bool:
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
