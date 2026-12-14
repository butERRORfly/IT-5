from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID, uuid4

from backend.src.application.exceptions.user import InvalidCredentials
from backend.src.application.ports.password_hasher_repository import PasswordHasherABC
from backend.src.application.services.client_access import find_rental_client_id
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.user import UserStatus
from backend.src.domain.user_session import UserSession, hash_session_token


@dataclass(frozen=True)
class LoginResult:
    user_id: UUID
    session_id: UUID
    roles: tuple[str, ...]
    can_rent: bool
    expires_at: datetime
    token: str = field(repr=False)


class LoginUser:
    def __init__(
        self,
        uow: UnitOfWorkABC,
        password_hasher: PasswordHasherABC,
        session_ttl: timedelta,
    ) -> None:
        self._uow = uow
        self._password_hasher = password_hasher
        self._session_ttl = session_ttl

    def execute(self, login: str, password: str) -> LoginResult:
        with self._uow as uow:
            user = uow.users.get_by_login(login)

        if user is None:
            raise InvalidCredentials()

        password_matches = self._password_hasher.verify_password(
            password_hash=user.password_hash,
            password=password,
        )

        if not password_matches or user.status is not UserStatus.ACTIVE:
            raise InvalidCredentials()

        with self._uow as uow:
            current_user = uow.users.get_by_login(login)
            if (
                current_user is None
                or current_user.id != user.id
                or current_user.status is not UserStatus.ACTIVE
                or current_user.password_hash != user.password_hash
            ):
                raise InvalidCredentials()

            roles = uow.users.get_role_codes(current_user.id)
            can_rent = find_rental_client_id(uow, current_user.id, roles) is not None
            token = token_urlsafe(32)
            now = datetime.now(UTC)
            user_session = UserSession(
                id=uuid4(),
                user_id=current_user.id,
                session_token_hash=hash_session_token(token),
                created_at=now,
                expires_at=now + self._session_ttl,
            )
            uow.sessions.add(user_session)
            uow.commit()

        return LoginResult(
            user_id=user_session.user_id,
            session_id=user_session.id,
            roles=roles,
            can_rent=can_rent,
            expires_at=user_session.expires_at,
            token=token,
        )
