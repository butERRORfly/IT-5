from abc import ABC, abstractmethod


class PasswordHasherABC(ABC):
    @abstractmethod
    def hash_password(self, password: str) -> str: ...

    @abstractmethod
    def verify_password(self, password_hash: str, password: str) -> bool: ...
