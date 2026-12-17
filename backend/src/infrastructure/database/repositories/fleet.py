from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.src.application.ports.rental_request_repository import FleetRepositoryABC
from backend.src.domain import fleet
from backend.src.domain.car import Car, CarStatus
from backend.src.infrastructure.database.errors import map_integrity_error
from backend.src.infrastructure.database.models.car import Car as CarModel
from backend.src.infrastructure.database.statements.fleet import (
    available_cars_statement,
    car_card_statement,
    car_disposal_statement,
    car_documents_statement,
    car_obligation_ids_statement,
    car_obligations_statement,
    car_page_statements,
    create_car_disposal_statement,
    create_car_document_statement,
    create_car_inspection_statement,
    create_car_statement,
    edit_car_statement,
    existing_locations_statement,
    fleet_file_statement,
    car_location_conflict_statement,
    last_car_inspection_statement,
    locations_statement,
)
from backend.src.infrastructure.database.statements.rental_request import (
    car_daily_rate_statement,
    rental_car_statement,
)


class PostgresFleetRepository(FleetRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_daily_rate(self, car_id: UUID) -> Decimal | None:
        statement = car_daily_rate_statement(car_id)
        return self._session.scalars(statement).one_or_none()

    def get_car(self, car_id: UUID, *, for_update: bool = False) -> Car | None:
        statement = rental_car_statement(car_id, for_update=for_update)
        car = self._session.execute(statement).one_or_none()
        if car is None:
            return None
        return Car(status=CarStatus(car.status), current_location_id=car.current_location_id)

    def get_existing_location_ids(self, location_ids: set[UUID]) -> set[UUID]:
        statement = existing_locations_statement(location_ids)
        return set(self._session.scalars(statement))

    def get_card(self, car_id: UUID, *, for_update: bool = False) -> fleet.FleetCar | None:
        row = self._session.scalars(car_card_statement(car_id, for_update=for_update)).one_or_none()
        return self._to_car(row) if row is not None else None

    def list_cars(self, filters: fleet.FleetFilters) -> tuple[list[fleet.FleetCar], int]:
        items, count = car_page_statements(filters)
        rows = [self._to_car(row) for row in self._session.scalars(items)]
        return rows, self._session.execute(count).scalar_one()

    def list_available(self) -> list[fleet.FleetCar]:
        return [self._to_car(row) for row in self._session.scalars(available_cars_statement())]

    def list_locations(self) -> list[fleet.FleetLocation]:
        return [
            fleet.FleetLocation(row.id, row.name, row.address)
            for row in self._session.scalars(locations_statement())
        ]

    def list_documents(self, car_id: UUID) -> list[fleet.CarDocument]:
        return [
            fleet.CarDocument(
                row.id, row.car_id, fleet.CarDocumentType(row.document_type),
                row.document_number, row.uploaded_at, row.file_url,
            )
            for row in self._session.scalars(car_documents_statement(car_id))
        ]

    def get_disposal(self, car_id: UUID) -> fleet.CarDisposal | None:
        row = self._session.scalars(car_disposal_statement(car_id)).one_or_none()
        if row is None:
            return None
        return fleet.CarDisposal(
            row.id, row.car_id, fleet.CarDisposalType(row.disposal_type),
            row.decision_date, row.reason, row.document_url,
        )

    def get_last_inspection(self, car_id: UUID) -> fleet.CarInspection | None:
        row = self._session.scalars(last_car_inspection_statement(car_id)).one_or_none()
        if row is None:
            return None
        return fleet.CarInspection(
            row.id, row.car_id, row.inspected_at, row.mileage, row.condition_description,
            fleet.CarInspectionResult(row.result), row.act_file_url,
        )

    def list_obligation_ids(self, car_id: UUID) -> list[UUID]:
        return list(self._session.scalars(car_obligation_ids_statement(car_id)))

    def has_obligations(self, car_id: UUID) -> bool:
        return self._session.execute(car_obligations_statement(car_id)).scalar_one()

    def has_location_conflict(self, car_id: UUID, location_id: UUID | None) -> bool:
        return self._session.execute(car_location_conflict_statement(car_id, location_id)).scalar_one()

    def get_file_key(self, car_id: UUID, file_type: fleet.FleetFileType, record_id: UUID) -> str | None:
        return self._session.scalars(fleet_file_statement(car_id, file_type, record_id)).one_or_none()

    def add_car(self, car: fleet.FleetCar) -> None:
        self._execute_write(create_car_statement(car))

    def add_document(self, document: fleet.CarDocument) -> None:
        self._execute_write(create_car_document_statement(document))

    def add_inspection(self, inspection: fleet.CarInspection) -> None:
        self._execute_write(create_car_inspection_statement(inspection))

    def add_disposal(self, disposal: fleet.CarDisposal) -> None:
        self._execute_write(create_car_disposal_statement(disposal))

    def update_car(self, car_id: UUID, values: dict[str, object]) -> None:
        self._execute_write(edit_car_statement(car_id, values))

    def _execute_write(self, statement) -> None:
        try:
            self._session.execute(statement)
        except IntegrityError as exc:
            mapped = map_integrity_error(exc)
            if mapped is None:
                raise
            raise mapped from exc

    @staticmethod
    def _to_car(row: CarModel) -> fleet.FleetCar:
        return fleet.FleetCar(
            row.id, row.vin, row.brand, row.model, row.license_plate, row.daily_rate,
            CarStatus(row.status), row.current_location_id, row.registered_at,
        )
