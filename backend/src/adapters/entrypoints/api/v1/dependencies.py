from datetime import timedelta
from uuid import UUID

from fastapi import Request

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.errors import SessionRequired
from backend.src.application.services.get_current_user import GetCurrentUser
from backend.src.application.services.login_user import LoginUser
from backend.src.application.services.logout_user import LogoutUser
from backend.src.application.services.register_user import RegisterUser
from backend.src.application.services.rental_request import RentalRequestService
from backend.src.core.config import settings
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import SESSION_COOKIE_NAME
from backend.src.infrastructure.database.postgres import session_factory
from backend.src.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from backend.src.infrastructure.utils.password_hasher import ArgonPasswordHasherABC


def get_register_user() -> RegisterUser:
    return RegisterUser(
        uow=SqlAlchemyUnitOfWork(session_factory),
        password_hasher=ArgonPasswordHasherABC(),
    )


def get_login_user() -> LoginUser:
    return LoginUser(
        uow=SqlAlchemyUnitOfWork(session_factory),
        password_hasher=ArgonPasswordHasherABC(),
        session_ttl=timedelta(seconds=settings.session_ttl_seconds),
    )


def get_logout_user() -> LogoutUser:
    return LogoutUser(SqlAlchemyUnitOfWork(session_factory))


def get_current_user_or_none(request: Request) -> User | None:
    current = get_current_session_or_none(request)
    return current[0] if current else None


def get_current_session_or_none(request: Request) -> tuple[User, UUID] | None:
    service = GetCurrentUser(SqlAlchemyUnitOfWork(session_factory))
    return service.execute_with_session(request.cookies.get(SESSION_COOKIE_NAME))


def get_required_session(request: Request) -> tuple[User, UUID]:
    current = get_current_session_or_none(request)
    if current is None:
        raise SessionRequired()
    return current


def get_rental_request_service() -> RentalRequestService:
    return RentalRequestService(SqlAlchemyUnitOfWork(session_factory))


def get_rental_request_user(request: Request) -> User:
    user, session_id = get_required_session(request)
    if request.method == "POST":
        require_csrf(request, session_id)
    return user
