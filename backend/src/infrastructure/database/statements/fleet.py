from dataclasses import asdict
from uuid import UUID

from sqlalchemy import Select, and_, func, insert, or_, select, update

from backend.src.domain import fleet
from backend.src.domain.car import CarStatus
from backend.src.domain.rental import RentalStatus
from backend.src.infrastructure.database.models.car import Car
from backend.src.infrastructure.database.models.car_disposal import CarDisposal
from backend.src.infrastructure.database.models.car_document import CarDocument
from backend.src.infrastructure.database.models.car_inspection import CarInspection
from backend.src.infrastructure.database.models.location import Location
from backend.src.infrastructure.database.models.rental import Rental
from backend.src.infrastructure.database.statements.rental_request import blocking_rentals, overlapping_rentals


def car_card_statement(car_id: UUID, *, for_update: bool = False) -> Select[Car]:
    statement = select(Car).where(Car.id == car_id)
    return statement.with_for_update().execution_options(populate_existing=True) if for_update else statement


def car_page_statements(filters: fleet.FleetFilters):
    conditions = []
    for column, value in (
        (Car.id, filters.id), (Car.status, filters.status), (Car.current_location_id, filters.location_id),
    ):
        if value is not None:
            conditions.append(column == value)
    if filters.period_from is not None and filters.period_to is not None:
        conditions.append(overlapping_rentals(Car.id, filters.period_from, filters.period_to).exists())

    statement = (
        select(Car).where(*conditions).order_by(Car.id.desc())
        .offset((filters.page - 1) * filters.page_size).limit(filters.page_size)
    )
    count = select(func.count()).select_from(Car).where(*conditions)
    return statement, count


def available_cars_statement():
    return select(Car).where(Car.status == CarStatus.AVAILABLE).order_by(Car.id.desc())


def locations_statement():
    return select(Location).order_by(Location.name, Location.id)


def existing_locations_statement(location_ids: set[UUID]):
    return select(Location.id).where(Location.id.in_(location_ids))


def car_documents_statement(car_id: UUID):
    return select(CarDocument).where(CarDocument.car_id == car_id).order_by(
        CarDocument.document_type, CarDocument.id,
    )


def car_disposal_statement(car_id: UUID):
    return select(CarDisposal).where(CarDisposal.car_id == car_id)


def last_car_inspection_statement(car_id: UUID):
    return select(CarInspection).where(CarInspection.car_id == car_id).order_by(
        CarInspection.inspected_at.desc(), CarInspection.id.desc(),
    ).limit(1)


def car_obligation_ids_statement(car_id: UUID):
    return blocking_rentals(car_id).order_by(Rental.id)


def car_obligations_statement(car_id: UUID):
    return select(blocking_rentals(car_id).exists())


def car_location_conflict_statement(car_id: UUID, location_id: UUID | None):
    matching = blocking_rentals(car_id).where(or_(
        Rental.pickup_location_id.is_distinct_from(location_id),
        and_(Rental.status == RentalStatus.ACTIVE, Rental.actual_return_at.is_(None)),
    ))
    return select(matching.exists())


def fleet_file_statement(car_id: UUID, file_type: fleet.FleetFileType, record_id: UUID):
    model, key = {
        fleet.FleetFileType.DOCUMENT: (CarDocument, CarDocument.file_url),
        fleet.FleetFileType.INSPECTION: (CarInspection, CarInspection.act_file_url),
        fleet.FleetFileType.DISPOSAL: (CarDisposal, CarDisposal.document_url),
    }[file_type]
    return select(key).where(model.car_id == car_id, model.id == record_id)


def create_car_statement(car: fleet.FleetCar):
    return insert(Car).values(**asdict(car))


def create_car_document_statement(document: fleet.CarDocument):
    return insert(CarDocument).values(**asdict(document))


def create_car_inspection_statement(inspection: fleet.CarInspection):
    return insert(CarInspection).values(**asdict(inspection))


def create_car_disposal_statement(disposal: fleet.CarDisposal):
    return insert(CarDisposal).values(**asdict(disposal))


def edit_car_statement(car_id: UUID, values: dict[str, object]):
    return update(Car).where(Car.id == car_id).values(**values)
