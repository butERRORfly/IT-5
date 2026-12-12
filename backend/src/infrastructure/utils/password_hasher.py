from argon2 import PasswordHasher as Argon2
from backend.src.application.ports.password_hash import PasswordHasherABC


class ArgonPasswordHasherABC(PasswordHasherABC):
    def __init__(self) -> None:
        self._hasher = Argon2()

    def hash_password(self, password: str) -> str:
        return self._hasher.hash(password)
