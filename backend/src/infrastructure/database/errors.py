from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError

from backend.src.infrastructure.constants.constants import UNIQUE_VIOLATIONS


def map_integrity_error(exc: IntegrityError) -> Exception | None:
    error = exc.orig
    if not isinstance(error, UniqueViolation):
        return None

    diag = error.diag
    table_name = diag.table_name
    constraint_name = diag.constraint_name

    if table_name is None or constraint_name is None:
        return None

    mapping = UNIQUE_VIOLATIONS.get((table_name, constraint_name))
    if mapping is None:
        return None

    exception_type, message = mapping
    return exception_type(message)
