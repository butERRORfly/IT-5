from sqlalchemy.orm import Session

from src.infra.db.statements import rental_operations as queries
from src.modules.rental_operations.application.records import LockedRental, RentalRecords


class PostgresRentalRecords(RentalRecords):
    def __init__(self, session: Session) -> None:
        self._session = session

    def lock_for_operation(self, rental_id: int) -> LockedRental | None:
        car = self._session.execute(queries.lock_rental_car(rental_id)).one_or_none()
        if car is None:
            return None
        rental = self._session.execute(queries.lock_rental(rental_id, car.id)).one_or_none()
        if rental is None:
            return None
        stages = self._session.scalars(queries.inspection_stages(rental_id))
        return LockedRental(rental.id, car.id, car.status, rental.status, rental.actual_return_at, frozenset(stages))
