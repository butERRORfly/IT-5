from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.infrastructure.database.errors import map_integrity_error
from backend.src.infrastructure.database.repositories.fleet import PostgresFleetRepository
from backend.src.infrastructure.database.repositories.inspection import PostgresInspectionRepository
from backend.src.infrastructure.database.repositories.payment import PostgresPaymentRepository
from backend.src.infrastructure.database.repositories.registration_request import PostgresRegistrationRequestRepository
from backend.src.infrastructure.database.repositories.rental_request import (
    PostgresClientRepository,
    PostgresRentalRepository,
    PostgresRentalRequestRepository,
)
from backend.src.infrastructure.database.repositories.statistics import PostgresStatisticsRepository
from backend.src.infrastructure.database.repositories.user import PostgresUserRepository
from backend.src.infrastructure.database.repositories.user_session import (
    PostgresUserSessionRepositoryABC,
)


class SqlAlchemyUnitOfWork(UnitOfWorkABC):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    @property
    def _active_session(self) -> Session:
        if self._session is None:
            raise RuntimeError("UnitOfWork должен использоваться внутри with")
        return self._session

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        session = self._session_factory()
        self._session = session
        self.users = PostgresUserRepository(session)
        self.sessions = PostgresUserSessionRepositoryABC(session)
        self.clients = PostgresClientRepository(session)
        self.fleet = PostgresFleetRepository(session)
        self.rentals = PostgresRentalRepository(session)
        self.inspections = PostgresInspectionRepository(session)
        self.payments = PostgresPaymentRepository(session)
        self.statistics = PostgresStatisticsRepository(session)
        self.rental_requests = PostgresRentalRequestRepository(session)
        self.registration_requests = PostgresRegistrationRequestRepository(session)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is not None:
                self.rollback()
        finally:
            if self._session is not None:
                self._session.close()
                self._session = None

    def set_actor_user_id(self, actor_user_id: UUID) -> None:
        self._active_session.execute(select(func.set_config("app.actor_user_id", str(actor_user_id), True)))

    def set_rental_cancellation_reason(self, reason: str) -> None:
        self._active_session.execute(select(func.set_config("app.rental_cancellation_reason", reason, True)))

    def set_rental_resolution_note(self, note: str | None) -> None:
        self._active_session.execute(select(func.set_config("app.rental_resolution_note", note or "", True)))

    def commit(self) -> None:
        try:
            self._active_session.commit()
        except IntegrityError as exc:
            mapped = map_integrity_error(exc)
            if mapped is None:
                raise
            raise mapped from exc

    def rollback(self) -> None:
        self._active_session.rollback()
