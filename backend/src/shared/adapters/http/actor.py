from dataclasses import dataclass

from fastapi import HTTPException


@dataclass(frozen=True)
class Actor:
    user_id: int
    roles: frozenset[str]
    client_id: int | None = None


def get_actor() -> Actor:
    """Fail closed until the session adapter is connected."""
    raise HTTPException(status_code=401, detail="A valid session is required")
