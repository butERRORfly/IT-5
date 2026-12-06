from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO
from uuid import UUID, uuid4

from src.shared.application.file_store import FileStore, InvalidUpload, StorageUnavailable


@dataclass(frozen=True)
class Upload:
    owner_id: int
    purpose: str
    key: str


class LocalFileStoreMock(FileStore):
    """Keep prepared files on disk and stage uploads in the current process."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._directory.mkdir(parents=True, exist_ok=True)
        self._uploads: dict[str, Upload] = {}
        self._fail_next_write = False

    def fail_next_write(self) -> None:
        self._fail_next_write = True

    def register_upload(self, content: bytes, *, owner_id: int, purpose: str) -> str:
        key = self._write(content)
        upload_id = uuid4().hex
        self._uploads[upload_id] = Upload(owner_id, purpose, key)
        return upload_id

    def prepare_upload(self, upload_id: str, actor: int, purpose: str) -> str:
        upload = self._uploads.get(upload_id)
        if upload is None or upload.owner_id != actor or upload.purpose != purpose:
            raise InvalidUpload("Upload does not match the owner and purpose")
        with self.open(upload.key) as original:
            return self._write(original.read())

    def store_generated_document(self, content: bytes, purpose: str) -> str:
        return self._write(content)

    def discard_prepared(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

    def _path(self, key: str) -> Path:
        if UUID(key).hex != key:
            raise ValueError("Invalid storage key")
        return self._directory / key

    def _write(self, content: bytes) -> str:
        if self._fail_next_write:
            self._fail_next_write = False
            raise StorageUnavailable("Simulated storage write failure")
        key = uuid4().hex
        with (self._directory / key).open("xb") as target:
            target.write(content)
        return key
