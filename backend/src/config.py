import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str | None = None
    mock_files_directory: Path = Path(".local/mock-files")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.environ.get("DATABASE_URL"),
            mock_files_directory=Path(os.environ.get("MOCK_FILES_DIRECTORY", ".local/mock-files")),
        )
