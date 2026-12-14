from base64 import urlsafe_b64decode
from functools import cache
from hmac import digest
from os import environ

from cryptography.fernet import Fernet

from backend.src.application.ports.passport_encryption_repository import PassportCipherABC


class PassportCipher(PassportCipherABC):
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key)
        self._fingerprint_key = digest(
            urlsafe_b64decode(key), b"clients.passport_number_fingerprint", "sha256"
        )

    def encrypt(self, passport_number: str) -> str:
        return self._fernet.encrypt(passport_number.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")

    def fingerprint(self, passport_number: str) -> bytes:
        return digest(self._fingerprint_key, passport_number.encode("utf-8"), "sha256")


@cache
def get_passport_cipher() -> PassportCipher:
    key = environ.get("PASSPORT_FERNET_KEY")
    if not key:
        raise RuntimeError("Укажите PASSPORT_FERNET_KEY")
    try:
        return PassportCipher(key)
    except ValueError:
        raise RuntimeError("PASSPORT_FERNET_KEY должен содержать корректный Fernet-ключ") from None
