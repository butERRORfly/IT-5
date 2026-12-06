from abc import ABC, abstractmethod
from typing import BinaryIO


class InvalidUpload(ValueError):
    """The upload is missing or belongs to a different owner or purpose."""


class StorageUnavailable(OSError):
    """A temporary storage failure prevented the requested operation."""


class FileStore(ABC):
    @abstractmethod
    def register_upload(self, content: bytes, *, owner_id: int, purpose: str) -> str:
        """Stage a file for an authenticated user's operation."""

    @abstractmethod
    def prepare_upload(self, upload_id: str, actor: int, purpose: str) -> str:
        """Return a storage key for a validated upload."""

    @abstractmethod
    def discard_prepared(self, key: str) -> None:
        """Remove an uncommitted prepared file without affecting the staged upload."""

    @abstractmethod
    def store_generated_document(self, content: bytes, purpose: str) -> str:
        """Return a storage key for a generated document."""

    @abstractmethod
    def open(self, key: str) -> BinaryIO:
        """Read a file after the calling use case has checked access."""
