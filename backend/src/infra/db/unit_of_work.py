from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker


class PostgresUnitOfWork:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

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
