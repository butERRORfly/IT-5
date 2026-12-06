from sqlalchemy import insert, select, update

from src.infra.db.models import Car, CarDisposal, CarDocument, CarInspection, Location, rental_rows

HISTORY = {
    "documents": (CarDocument, "file_url"),
    "inspections": (CarInspection, "act_file_url"),
    "disposals": (CarDisposal, "document_url"),
}


def locations():
    return select(Location.__table__).order_by(Location.id)


def location_exists(identity):
    return select(Location.id).where(Location.id == identity)


def car(identity, lock):
    stmt = select(Car.__table__).where(Car.id == identity)
    return stmt.with_for_update() if lock else stmt


def obligations(identity):
    r = rental_rows.c
    return select(r.id, r.pickup_location_id).where(
        r.car_id == identity, r.status.in_(("reserved", "confirmed", "active"))
    ).order_by(r.id)


def has_disposal(identity):
    return select(CarDisposal.id).where(CarDisposal.car_id == identity)


def latest_inspection_at(identity):
    return select(CarInspection.inspected_at).where(CarInspection.car_id == identity).order_by(
        CarInspection.inspected_at.desc(),
    ).limit(1)


def insert_record(model, fields):
    return insert(model.__table__).values(**fields).returning(*model.__table__.columns)


def update_car(identity, fields):
    return update(Car.__table__).where(Car.id == identity).values(**fields).returning(*Car.__table__.columns)


def history(identity, model):
    return select(model.__table__).where(model.car_id == identity).order_by(model.id)


def file_key(identity, kind, record_id):
    model, key = HISTORY[kind]
    return select(getattr(model, key)).where(model.car_id == identity, model.id == record_id)
