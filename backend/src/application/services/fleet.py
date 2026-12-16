import logging
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast
from uuid import UUID, uuid4

from backend.src.application.exceptions.fleet import (
    CarAlreadyDisposed,
    CarHasObligations,
    FleetFileNotFound,
    InvalidCarDocuments,
    InvalidCarInspection,
    InvalidCarState,
)
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.rental_request import CarNotFound, LocationNotFound
from backend.src.application.exceptions.upload import UploadNotFound
from backend.src.application.ports.object_storage_repository import ObjectStorageABC
from backend.src.application.services.file_storage import PreparedUpload, prepare_upload, upload_content_type
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain import fleet
from backend.src.domain.car import CarStatus
from backend.src.domain.files import UploadPurpose
from backend.src.infrastructure.constants.constants import MAX_DOCUMENT_BYTES

logger = logging.getLogger(__name__)

_DISPOSED = (CarStatus.WRITTEN_OFF, CarStatus.SOLD)
_UPLOAD_PURPOSES = {
    fleet.FleetFileType.DOCUMENT: UploadPurpose.CAR_DOCUMENT,
    fleet.FleetFileType.INSPECTION: UploadPurpose.INSPECTION_ACT,
    fleet.FleetFileType.DISPOSAL: UploadPurpose.DISPOSAL_DOCUMENT,
}


@dataclass(frozen=True)
class CarDocumentUpload:
    document_type: fleet.CarDocumentType
    document_number: str | None
    upload_id: UUID


class FleetService:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def available_cars(self) -> list[fleet.FleetCar]:
        with self._uow as uow:
            return uow.fleet.list_available()

    def locations(self) -> list[fleet.FleetLocation]:
        with self._uow as uow:
            return uow.fleet.list_locations()

    def list_cars(self, filters: fleet.FleetFilters) -> tuple[list[fleet.FleetCar], int]:
        with self._uow as uow:
            return uow.fleet.list_cars(filters)

    def get_card(
            self, car_id: UUID,
    ) -> tuple[fleet.FleetCar, list[fleet.CarDocument], fleet.CarInspection | None, fleet.CarDisposal | None]:
        with self._uow as uow:
            car = self._get_car(uow, car_id)
            return (
                car, uow.fleet.list_documents(car_id),
                uow.fleet.get_last_inspection(car_id), uow.fleet.get_disposal(car_id),
            )

    def register(
            self, actor: UUID, vin: str, brand: str, model: str, license_plate: str,
            daily_rate: Decimal, current_location_id: UUID, documents: list[CarDocumentUpload],
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[fleet.FleetCar, list[fleet.CarDocument]]:
        if (
            len(documents) != len(fleet.CarDocumentType)
            or {document.document_type for document in documents} != set(fleet.CarDocumentType)
            or len({document.upload_id for document in documents}) != len(documents)
        ):
            raise InvalidCarDocuments()
        with self._uow as uow:
            self._check_location(uow, current_location_id)

        storage = get_storage()
        with ExitStack() as cleanup:
            prepared = [
                self._prepare(cleanup, storage, actor, document.upload_id, UploadPurpose.CAR_DOCUMENT)
                for document in documents
            ]
            if len({file.digest for file in prepared}) != len(prepared):
                raise InvalidCarDocuments()

            with self._uow as uow:
                self._check_location(uow, current_location_id)
                now = datetime.now(UTC)
                if any(file.expires_at <= now for file in prepared):
                    raise UploadNotFound()
                car = fleet.FleetCar(
                    uuid4(), vin, brand, model, license_plate, daily_rate,
                    CarStatus.MAINTENANCE, current_location_id, now,
                )
                attached = [
                    fleet.CarDocument(uuid4(), car.id, document.document_type, document.document_number, now, file.key)
                    for document, file in zip(documents, prepared, strict=True)
                ]
                uow.set_actor_user_id(actor)
                uow.fleet.add_car(car)
                for document in attached:
                    uow.fleet.add_document(document)
                # Retain files if COMMIT has an uncertain outcome.
                cleanup.pop_all()
                uow.commit()
                return car, attached

    def edit(self, actor: UUID, car_id: UUID, values: dict[str, object]) -> tuple[
            fleet.FleetCar, list[fleet.CarDocument],
    ]:
        with self._uow as uow:
            car = self._get_car(uow, car_id, for_update=True)
            if car.status in _DISPOSED:
                raise InvalidCarState()
            changes = {key: value for key, value in values.items() if getattr(car, key) != value}
            if "current_location_id" in changes:
                if car.status is CarStatus.RENTED:
                    raise InvalidCarState()
                location_id = cast(UUID | None, changes["current_location_id"])
                self._check_location(uow, location_id)
                if uow.fleet.has_location_conflict(car_id, location_id):
                    raise CarHasObligations()
            documents = uow.fleet.list_documents(car_id)
            if changes:
                uow.set_actor_user_id(actor)
                uow.fleet.update_car(car_id, changes)
                uow.commit()
            return replace(car, **changes), documents

    def inspect(
            self, actor: UUID, car_id: UUID, inspected_at: datetime, mileage: int,
            description: str, result: fleet.CarInspectionResult, act_upload_id: UUID | None,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[fleet.CarInspection, CarStatus, list[UUID]]:
        with ExitStack() as cleanup:
            act = None
            if act_upload_id is not None:
                with self._uow as uow:
                    self._check_inspectable(self._get_car(uow, car_id))
                act = self._prepare(cleanup, get_storage(), actor, act_upload_id, UploadPurpose.INSPECTION_ACT)

            with self._uow as uow:
                car = self._get_car(uow, car_id, for_update=True)
                self._check_inspectable(car)
                now = datetime.now(UTC)
                if act is not None and act.expires_at <= now:
                    raise UploadNotFound()
                previous = uow.fleet.get_last_inspection(car_id)
                if inspected_at > now or (
                    previous is not None and (inspected_at <= previous.inspected_at or mileage < previous.mileage)
                ):
                    raise InvalidCarInspection()
                inspection = fleet.CarInspection(
                    uuid4(), car_id, inspected_at, mileage, description, result, act.key if act else None,
                )
                status = CarStatus.AVAILABLE if result is fleet.CarInspectionResult.PASSED else CarStatus.MAINTENANCE
                affected = uow.fleet.list_obligation_ids(car_id) if status is CarStatus.MAINTENANCE else []
                uow.set_actor_user_id(actor)
                uow.fleet.add_inspection(inspection)
                if status is not car.status:
                    uow.fleet.update_car(car_id, {"status": status})
                cleanup.pop_all()
                uow.commit()
                return inspection, status, affected

    def dispose(
            self, actor: UUID, car_id: UUID, disposal_type: fleet.CarDisposalType,
            decision_date: date, reason: str, upload_id: UUID,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> tuple[fleet.CarDisposal, CarStatus]:
        with self._uow as uow:
            self._check_disposable(uow, self._get_car(uow, car_id))
        with ExitStack() as cleanup:
            document = self._prepare(cleanup, get_storage(), actor, upload_id, UploadPurpose.DISPOSAL_DOCUMENT)
            with self._uow as uow:
                car = self._get_car(uow, car_id, for_update=True)
                self._check_disposable(uow, car)
                if document.expires_at <= datetime.now(UTC):
                    raise UploadNotFound()
                disposal = fleet.CarDisposal(uuid4(), car_id, disposal_type, decision_date, reason, document.key)
                status = CarStatus.WRITTEN_OFF if disposal_type is fleet.CarDisposalType.WRITE_OFF else CarStatus.SOLD
                uow.set_actor_user_id(actor)
                uow.fleet.add_disposal(disposal)
                uow.fleet.update_car(car_id, {"status": status})
                cleanup.pop_all()
                uow.commit()
                return disposal, status

    def download(
            self, car_id: UUID, file_type: fleet.FleetFileType, record_id: UUID,
            get_storage: Callable[[], ObjectStorageABC],
    ) -> bytes:
        with self._uow as uow:
            key = uow.fleet.get_file_key(car_id, file_type, record_id)
            if key is None:
                raise FleetFileNotFound()
        storage = get_storage()
        metadata = storage.get_metadata(key)
        if metadata is None:
            raise FleetFileNotFound()
        if not 0 < metadata.size_bytes <= MAX_DOCUMENT_BYTES:
            raise ObjectStorageUnavailable()
        content = storage.get(key)
        if len(content) != metadata.size_bytes or upload_content_type(content, _UPLOAD_PURPOSES[file_type]) is None:
            raise ObjectStorageUnavailable()
        return content

    @staticmethod
    def _get_car(uow: UnitOfWorkABC, car_id: UUID, *, for_update: bool = False) -> fleet.FleetCar:
        car = uow.fleet.get_card(car_id, for_update=for_update)
        if car is None:
            raise CarNotFound()
        return car

    @staticmethod
    def _check_location(uow: UnitOfWorkABC, location_id: UUID | None) -> None:
        if location_id is not None and not uow.fleet.get_existing_location_ids({location_id}):
            raise LocationNotFound("current_location_id")

    @staticmethod
    def _check_inspectable(car: fleet.FleetCar) -> None:
        if car.status not in (CarStatus.AVAILABLE, CarStatus.MAINTENANCE):
            raise InvalidCarState()

    @staticmethod
    def _check_disposable(uow: UnitOfWorkABC, car: fleet.FleetCar) -> None:
        if car.status in _DISPOSED or uow.fleet.get_disposal(car.id) is not None:
            raise CarAlreadyDisposed()
        if uow.fleet.has_obligations(car.id):
            raise CarHasObligations()
        if car.status is CarStatus.RENTED:
            raise InvalidCarState()

    @staticmethod
    def _prepare(
            cleanup: ExitStack, storage: ObjectStorageABC, actor: UUID, upload_id: UUID, purpose: UploadPurpose,
    ) -> PreparedUpload:
        file = prepare_upload(upload_id, actor, purpose, storage=storage)
        cleanup.callback(FleetService._delete_file, storage, file.key)
        return file

    @staticmethod
    def _delete_file(storage: ObjectStorageABC, key: str) -> None:
        try:
            storage.delete(key)
        except ObjectStorageUnavailable:
            logger.warning("Не удалось удалить непривязанный файл автопарка")
