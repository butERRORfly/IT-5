from abc import ABC, abstractmethod


class PasswordHasherABC(ABC):
    @abstractmethod
    def hash_password(self, password: str) -> str: ...