from sqlalchemy.orm import Session

from backend.src.application.ports.user_repository import UserRepositoryABC
from backend.src.domain.user import User
from backend.src.infrastructure.database.models.user import User as UserModel


class PostgresUserRepository(UserRepositoryABC):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> None:
        self._session.add(
            UserModel(
                id=user.id,
                login=user.login,
                password_hash=user.password_hash,
                status=user.status.value,
            )
        )
