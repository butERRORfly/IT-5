from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class ObjectMetadata:
    content_type: str
    size_bytes: int
    attributes: dict[str, str]


class ObjectStorageABC(ABC):
    @abstractmethod
    def put(
            self, key: str, content: bytes, content_type: str, *, metadata: dict[str, str] | None = None,
    ) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...

    @abstractmethod
    def get_metadata(self, key: str) -> ObjectMetadata | None: ...

    @abstractmethod
    def list_keys(self, prefix: str) -> Iterator[str]: ...
