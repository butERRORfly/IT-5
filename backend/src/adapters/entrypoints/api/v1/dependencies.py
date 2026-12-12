from backend.src.application.services.register_user import RegisterUser
from backend.src.infrastructure.database.postgres import session_factory
from backend.src.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from backend.src.infrastructure.utils.password_hasher import ArgonPasswordHasherABC


def get_register_user() -> RegisterUser:
    return RegisterUser(
        uow=SqlAlchemyUnitOfWork(session_factory),
        password_hasher=ArgonPasswordHasherABC(),
    )
