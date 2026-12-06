from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import IntegrityError
from src.infra.db.repositories.fleet.records import PostgresFleetRecords
from src.modules.fleet.application.ports import FleetError, FleetRecords, FleetUnitOfWork

from src.infra.db.repositories.rental_operations.payments import PostgresRentalPayments
from src.infra.db.repositories.rental_operations.records import PostgresRentalRecords
from src.modules.rental_operations.application.records import RentalOperation, RentalOperationUnitOfWork


class PostgresUnitOfWork(RentalOperationUnitOfWork, FleetUnitOfWork):
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    @contextmanager
    def fleet(self, actor_user_id: int) -> Iterator[FleetRecords]:
        try:
            with self.transaction(actor_user_id=actor_user_id) as session:
                yield PostgresFleetRecords(session)
        except IntegrityError as error:
            name = error.orig.diag.constraint_name
            if name == "uq_cars_vin":
                raise FleetError(409, "VIN_ALREADY_EXISTS", "VIN уже зарегистрирован") from error
            if name == "uq_cars_license_plate":
                raise FleetError(409, "PLATE_ALREADY_EXISTS", "Госномер уже зарегистрирован") from error
            raise

    @contextmanager
    def locked_operation(
        self, rental_id: int, *, actor_user_id: int, request_id: str = "", operation_reason: str = "",
    ) -> Iterator[RentalOperation]:
        with self.transaction(actor_user_id=actor_user_id, request_id=request_id, operation_reason=operation_reason) as session:
            rental = PostgresRentalRecords(session).lock_for_operation(rental_id)
            yield RentalOperation(rental, PostgresRentalPayments(session))

    @contextmanager
    def transaction(
        self, *, actor_user_id: int | None = None, request_id: str = "", operation_reason: str = "",
    ) -> Iterator[Session]:
        with self._sessions.begin() as session:
            session.execute(text("""
                SELECT set_config('rental.actor_user_id', :actor, true),
                       set_config('rental.request_id', :request, true),
                       set_config('rental.operation_reason', :reason, true)
            """), {
                "actor": str(actor_user_id) if actor_user_id is not None else "",
                "request": request_id, "reason": operation_reason,
            })
            yield session
