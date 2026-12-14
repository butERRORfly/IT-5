from datetime import UTC, datetime
from uuid import UUID

from backend.src.application.services.unit_of_work import UnitOfWorkABC


class LogoutUser:
    def __init__(self, uow: UnitOfWorkABC) -> None:
        self._uow = uow

    def execute(self, session_id: UUID) -> None:
        with self._uow as uow:
            uow.sessions.revoke(session_id, revoked_at=datetime.now(UTC))
            uow.commit()
