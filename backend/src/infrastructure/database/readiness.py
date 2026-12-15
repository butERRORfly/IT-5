from functools import cache
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.util import CommandError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.src.infrastructure.database.postgres import engine


@cache
def _migration_heads() -> frozenset[str]:
    config_path = Path(__file__).resolve().parents[4] / "alembic.ini"
    return frozenset(ScriptDirectory.from_config(Config(str(config_path))).get_heads())


def is_database_ready() -> bool:
    try:
        expected = _migration_heads()
        with engine.connect() as connection:
            connection.execute(text("SET LOCAL statement_timeout = '2s'"))
            applied = connection.scalars(text("SELECT version_num FROM public.alembic_version"))
            return bool(expected) and frozenset(applied) == expected
    except (CommandError, OSError, SQLAlchemyError):
        return False
