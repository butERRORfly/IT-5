from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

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
    isolation_level="READ COMMITTED",
    connect_args={"connect_timeout": 3},
    pool_pre_ping=True,
    hide_parameters=True,
)

session_factory = sessionmaker(bind=engine)
