from abc import ABC, abstractmethod


class PassportCipherABC(ABC):
    @abstractmethod
    def encrypt(self, passport_number: str) -> str: ...

    @abstractmethod
    def decrypt(self, token: str) -> str: ...

    @abstractmethod
    def fingerprint(self, passport_number: str) -> bytes: ...
