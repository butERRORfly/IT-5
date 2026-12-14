from argon2 import PasswordHasher as Argon2
from argon2.exceptions import VerifyMismatchError

from backend.src.application.ports.password_hasher_repository import PasswordHasherABC


class ArgonPasswordHasherABC(PasswordHasherABC):
    def __init__(self) -> None:
        self._hasher = Argon2()

    def hash_password(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify_password(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except VerifyMismatchError:
            return False
