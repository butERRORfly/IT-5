from datetime import timedelta

from fastapi import Request

from backend.src.application.services.get_current_user import GetCurrentUser
from backend.src.application.services.login_user import LoginUser
from backend.src.application.services.register_user import RegisterUser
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
