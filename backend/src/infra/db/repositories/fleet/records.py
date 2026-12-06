from sqlalchemy.orm import Session

from src.infra.db.models import Car, CarDisposal, CarDocument, CarInspection
from src.infra.db.statements import fleet as queries
from src.modules.fleet.application.ports import FleetError, FleetRecords


class PostgresFleetRecords(FleetRecords):
    def __init__(self, session: Session):
        self.session = session

    def locations(self):
        return [dict(row) for row in self.session.execute(queries.locations()).mappings()]

    def location_exists(self, location_id):
        return self.session.scalar(queries.location_exists(location_id)) is not None

    def car(self, car_id, *, lock=False):
        row = self.session.execute(queries.car(car_id, lock)).mappings().one_or_none()
        if row is None:
            raise FleetError(404, "CAR_NOT_FOUND", "Автомобиль не найден")
        return dict(row)

    def obligations(self, car_id):
        return [dict(row) for row in self.session.execute(queries.obligations(car_id)).mappings()]

    def has_disposal(self, car_id):
        return self.session.scalar(queries.has_disposal(car_id)) is not None

    def latest_inspection_at(self, car_id):
        return self.session.scalar(queries.latest_inspection_at(car_id))

    def _insert(self, model, fields):
        return dict(self.session.execute(queries.insert_record(model, fields)).mappings().one())

    def register(self, fields, documents):
        car = self._insert(Car, fields)
        for document in documents:
            self._insert(CarDocument, document | {"car_id": car["id"]})
        return car | self.history(car["id"])

    def update_car(self, car_id, fields):
        return dict(self.session.execute(queries.update_car(car_id, fields)).mappings().one())

    def record_inspection(self, car_id, fields):
        return self._insert(CarInspection, fields | {"car_id": car_id})["id"]

    def record_disposal(self, car_id, fields):
        return self._insert(CarDisposal, fields | {"car_id": car_id})["id"]

    def history(self, car_id):
        result = {}
        for kind, (model, key) in queries.HISTORY.items():
            rows = self.session.execute(queries.history(car_id, model)).mappings()
            result[kind] = []
            for row in rows:
                item = dict(row)
                has_file = item.pop(key)
                item["download_url"] = f"/api/v1/admin/cars/{car_id}/{kind}/{row['id']}/file" if has_file else None
                result[kind].append(item)
        return result

    def file_key(self, car_id, kind, record_id):
        key = self.session.scalar(queries.file_key(car_id, kind, record_id))
        if key is None:
            raise FleetError(404, "FILE_NOT_FOUND", "Файл не найден")
        return key
