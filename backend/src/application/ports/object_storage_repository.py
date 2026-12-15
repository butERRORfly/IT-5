from abc import ABC, abstractmethod


class ObjectStorageABC(ABC):
    @abstractmethod
    def put(self, key: str, content: bytes, content_type: str) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...
