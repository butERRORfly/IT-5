from backend.src.application.ports.password_hasher_repository import PasswordHasherABC
from backend.src.application.services.unit_of_work import UnitOfWorkABC
from backend.src.domain.user import User


class RegisterUser:
    def __init__(
            self,
            uow: UnitOfWorkABC,
            password_hasher: PasswordHasherABC,
    ) -> None:
        self._uow = uow
        self._password_hasher = password_hasher

    def execute(self, login: str, password: str) -> User:
        password_hash = self._password_hasher.hash_password(password)
        user = User.register(login, password_hash)

        with self._uow as uow:
            uow.users.add(user)
            uow.commit()

        return user
