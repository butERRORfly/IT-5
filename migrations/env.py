from logging.config import fileConfig
from os import environ

from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import URL

from backend.src.infrastructure.database.models.audit_log import AuditLog
from backend.src.infrastructure.database.models.base import Base
from backend.src.infrastructure.database.models.car import Car
from backend.src.infrastructure.database.models.car_disposal import CarDisposal
from backend.src.infrastructure.database.models.car_document import CarDocument
from backend.src.infrastructure.database.models.car_inspection import CarInspection
from backend.src.infrastructure.database.models.client import Client
from backend.src.infrastructure.database.models.inspection import Inspection
from backend.src.infrastructure.database.models.inspection_photo import InspectionPhoto
from backend.src.infrastructure.database.models.location import Location
from backend.src.infrastructure.database.models.payment import Payment
from backend.src.infrastructure.database.models.registration_document import RegistrationDocument
from backend.src.infrastructure.database.models.registration_request import RegistrationRequest
from backend.src.infrastructure.database.models.rental import Rental
from backend.src.infrastructure.database.models.rental_request import RentalRequest
from backend.src.infrastructure.database.models.rental_status import RentalStatus
from backend.src.infrastructure.database.models.user import User
from backend.src.infrastructure.database.models.role import Role
from backend.src.infrastructure.database.models.user_role import UserRole
from backend.src.infrastructure.database.models.user_sessions import UserSession

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata


# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = create_engine(get_migration_url(), poolclass=pool.NullPool, hide_parameters=True)

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


def get_migration_url() -> str | URL:
    if migration_url := environ.get("MIGRATION_DATABASE_URL"):
        return migration_url

    return URL.create(
        "postgresql+psycopg",
        username=environ["MIGRATION_DB_USER"],
        password=environ["MIGRATION_DB_PASSWORD"],
        host=environ["MIGRATION_DB_HOST"],
        port=int(environ["MIGRATION_DB_PORT"]),
        database=environ["MIGRATION_DB_NAME"],
    )


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
