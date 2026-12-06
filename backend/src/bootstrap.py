from dataclasses import dataclass
from typing import Callable

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from src.config import Settings
from src.infra.db.postgres import build_engine, build_session_factory
from src.infra.db.repositories.rental_operations.payments import PostgresRentalPayments
from src.infra.db.unit_of_work import PostgresUnitOfWork
from src.modules.rental_operations.application.payment_records import RentalPayments
from src.shared.adapters.files.mock import LocalFileStoreMock
from src.shared.application.file_store import FileStore


@dataclass(frozen=True)
class Services:
    files: FileStore
    payments: Callable[[Session], RentalPayments]
    uow: PostgresUnitOfWork | None = None
    engine: Engine | None = None

    def close(self) -> None:
        if self.engine is not None:
            self.engine.dispose()


def build_services(settings: Settings) -> Services:
    files = LocalFileStoreMock(settings.mock_files_directory)
    if settings.database_url is None:
        return Services(files, PostgresRentalPayments)
    engine = build_engine(settings.database_url)
    return Services(files, PostgresRentalPayments, PostgresUnitOfWork(build_session_factory(engine)), engine)
