from sqlalchemy import Text, TypeDecorator
from sqlalchemy.engine import Dialect

from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher


class EncryptedPassportNumber(TypeDecorator[str]):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect: Dialect) -> str | None:
        if value is None:
            return None
        return get_passport_cipher().encrypt(value)

    def process_result_value(self, value: str | None, dialect: Dialect) -> str | None:
        if value is None:
            return None
        return get_passport_cipher().decrypt(value)
