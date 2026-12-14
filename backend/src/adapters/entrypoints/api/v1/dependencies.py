from datetime import timedelta
from hmac import compare_digest

from fastapi import Request

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for, is_origin_allowed
from backend.src.adapters.entrypoints.api.v1.errors import (
    RentalRequestCsrfError,
    RentalRequestOriginError,
    RentalRequestSessionRequired,
)
from backend.src.application.services.get_current_user import GetCurrentUser
from backend.src.application.services.login_user import LoginUser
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


def get_current_user_or_none(request: Request) -> User | None:
    service = GetCurrentUser(SqlAlchemyUnitOfWork(session_factory))
    return service.execute(request.cookies.get(SESSION_COOKIE_NAME))


def get_rental_request_service() -> RentalRequestService:
    return RentalRequestService(SqlAlchemyUnitOfWork(session_factory))


def get_rental_request_user(request: Request) -> User:
    service = GetCurrentUser(SqlAlchemyUnitOfWork(session_factory))
    current = service.execute_with_session(request.cookies.get(SESSION_COOKIE_NAME))
    if current is None:
        raise RentalRequestSessionRequired()

    user, session_id = current
    if request.method == "POST":
        if not is_origin_allowed(request):
            raise RentalRequestOriginError()
        token = request.headers.get("X-CSRF-Token", "").encode("utf-8")
        if not compare_digest(token, csrf_token_for(session_id).encode("ascii")):
            raise RentalRequestCsrfError()
    return user
