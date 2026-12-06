from sqlalchemy import select

from src.infra.db.models import Car, Inspection, rental_rows


def lock_rental_car(rental_id: int):
    car_id = select(rental_rows.c.car_id).where(rental_rows.c.id == rental_id).scalar_subquery()
    return select(Car.id, Car.status).where(Car.id == car_id).with_for_update(of=Car)


def lock_rental(rental_id: int, car_id: int):
    return select(rental_rows).where(
        rental_rows.c.id == rental_id, rental_rows.c.car_id == car_id,
    ).with_for_update()


def inspection_stages(rental_id: int):
    return select(Inspection.inspection_type).where(Inspection.rental_id == rental_id)
