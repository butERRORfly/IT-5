from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from uuid import UUID


@dataclass(frozen=True)
class UserSession:
    id: UUID
    user_id: UUID
    session_token_hash: bytes = field(repr=False)
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None


@dataclass(frozen=True)
class ActiveUserSession:
    id: UUID
    user_id: UUID
    expires_at: datetime


def hash_session_token(token: str) -> bytes:
    return sha256(token.encode("utf-8")).digest()
