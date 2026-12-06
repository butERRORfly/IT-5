from contextlib import contextmanager
from dataclasses import dataclass
import logging

from src.modules.fleet.application.ports import FleetError, FleetUnitOfWork
from src.shared.application.file_store import FileStore, InvalidUpload

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FleetService:
    uow: FleetUnitOfWork
    files: FileStore

    def prepare(self, upload_id, actor_id, purpose):
        try:
            return self.files.prepare_upload(upload_id, actor_id, purpose)
        except (InvalidUpload, FileNotFoundError) as error:
            raise FleetError(422, "INVALID_ATTACHMENT", "Проверьте владельца и назначение вложения") from error
        except OSError as error:
            raise FleetError(503, "STORAGE_UNAVAILABLE", "Не удалось подготовить файл") from error

    @contextmanager
    def prepared_files(self, actor_id, attachments):
        keys = []
        try:
            for upload_id, purpose in attachments:
                keys.append(self.prepare(upload_id, actor_id, purpose))
            yield keys
        except Exception:
            for key in keys:
                try:
                    self.files.discard_prepared(key)
                except OSError:
                    logger.exception("Could not discard uncommitted fleet file")
            raise

    def register(self, actor_id, fields, documents):
        kinds = {item["document_type"] for item in documents}
        if len(documents) != 3 or kinds != {"sts", "pts", "insurance"}:
            raise FleetError(422, "INCOMPLETE_PACKAGE", "Требуются СТС, ПТС и страховой полис")
        attachments = [(item["upload_id"], item["document_type"]) for item in documents]
        with self.prepared_files(actor_id, attachments) as keys, self.uow.fleet(actor_id) as repo:
            if not repo.location_exists(fields["current_location_id"]):
                raise FleetError(404, "LOCATION_NOT_FOUND", "Локация не найдена")
            prepared = [{
                "document_type": item["document_type"], "document_number": item["document_number"], "file_url": key,
            } for item, key in zip(documents, keys, strict=True)]
            return repo.register(fields | {"status": "maintenance"}, prepared)

    def patch(self, actor_id, car_id, fields):
        with self.uow.fleet(actor_id) as repo:
            car = repo.car(car_id, lock=True)
            if car["status"] in {"written_off", "sold"}:
                raise FleetError(409, "CAR_DISPOSED", "Автомобиль выбыл")
            if "current_location_id" in fields and fields["current_location_id"] != car["current_location_id"]:
                location = fields["current_location_id"]
                if not repo.location_exists(location):
                    raise FleetError(404, "LOCATION_NOT_FOUND", "Локация не найдена")
                if car["status"] == "rented" or any(row["pickup_location_id"] != location for row in repo.obligations(car_id)):
                    raise FleetError(409, "CAR_HAS_OBLIGATIONS", "Перемещение конфликтует с обязательствами")
            return repo.update_car(car_id, fields) if fields else car

    def inspect(self, actor_id, car_id, fields, act_upload_id):
        attachments = [(act_upload_id, "car_act")] if act_upload_id else []
        with self.prepared_files(actor_id, attachments) as keys, self.uow.fleet(actor_id) as repo:
            car = repo.car(car_id, lock=True)
            if car["status"] not in {"available", "maintenance"}:
                raise FleetError(409, "CAR_UNAVAILABLE", "Осмотр недоступен для текущего состояния машины")
            latest = repo.latest_inspection_at(car_id)
            if latest is not None and fields["inspected_at"] < latest:
                raise FleetError(409, "OUTDATED_INSPECTION", "Уже зарегистрирован более поздний осмотр")
            key = keys[0] if keys else None
            identity = repo.record_inspection(car_id, fields | {"act_file_url": key})
            status = "available" if fields["result"] == "passed" else "maintenance"
            repo.update_car(car_id, {"status": status})
            affected = [row["id"] for row in repo.obligations(car_id)] if status == "maintenance" else []
            return {"inspection_id": identity, "car_status": status, "affected_rental_ids": affected}

    def dispose(self, actor_id, car_id, fields, upload_id):
        with self.prepared_files(actor_id, [(upload_id, "disposal")]) as keys, self.uow.fleet(actor_id) as repo:
            car = repo.car(car_id, lock=True)
            if car["status"] in {"sold", "written_off"} or repo.has_disposal(car_id):
                raise FleetError(409, "CAR_DISPOSED", "Выбытие уже оформлено")
            if car["status"] == "rented" or repo.obligations(car_id):
                raise FleetError(409, "CAR_HAS_OBLIGATIONS", "Есть действующие обязательства")
            identity = repo.record_disposal(car_id, fields | {"document_url": keys[0]})
            status = "sold" if fields["disposal_type"] == "sale" else "written_off"
            repo.update_car(car_id, {"status": status})
            return fields | {"id": identity, "car_id": car_id, "car_status": status}
