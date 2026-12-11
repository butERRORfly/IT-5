from contextlib import AbstractContextManager

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from backend.src.core.config import settings

engine = create_engine(
    URL.create(
        drivername="postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password.get_secret_value(),
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    ),
    pool_pre_ping=True,
)

session_factory = sessionmaker(bind=engine)


def write_transaction() -> AbstractContextManager[Session]:
    return session_factory.begin()
