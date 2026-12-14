from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID, uuid4


class UserStatus(StrEnum):
    ACTIVE = "active"
    BLOCKED = "blocked"
    DISABLED = "disabled"


@dataclass(frozen=True)
class User:
    id: UUID
    login: str
    password_hash: str = field(repr=False)
    status: UserStatus

    @classmethod
    def register(cls, login: str, password_hash: str) -> "User":
        return cls(
            id=uuid4(),
            login=login,
            password_hash=password_hash,
            status=UserStatus.ACTIVE,
        )
