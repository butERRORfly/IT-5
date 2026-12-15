from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.src.application.ports.user_repository import UserRepositoryABC
from backend.src.domain.user import User, UserStatus
from backend.src.infrastructure.database.models.role import Role
from backend.src.infrastructure.database.models.user import User as UserModel
from backend.src.infrastructure.database.models.user_role import UserRole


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

    def get_by_login(self, login: str) -> User | None:
        statement = select(UserModel).where(UserModel.login == login)
        candidate = self._session.scalars(statement).one_or_none()
        return self._to_user(candidate)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._to_user(self._session.get(UserModel, user_id))

    @staticmethod
    def _to_user(candidate: UserModel | None) -> User | None:
        if candidate is None:
            return None

        return User(
            id=candidate.id,
            login=candidate.login,
            password_hash=candidate.password_hash,
            status=UserStatus(candidate.status),
        )

    def get_role_codes(self, user_id: UUID) -> tuple[str, ...]:
        statement = (
            select(Role.code)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id)
            .order_by(Role.code)
        )
        return tuple(self._session.scalars(statement))

    def assign_client_role(self, user_id: UUID) -> None:
        role_id = self._session.scalars(select(Role.id).where(Role.code == "client")).one()
        statement = (
            insert(UserRole)
            .values(user_id=user_id, role_id=role_id)
            .on_conflict_do_nothing(index_elements=[UserRole.user_id, UserRole.role_id])
        )
        self._session.execute(statement)
