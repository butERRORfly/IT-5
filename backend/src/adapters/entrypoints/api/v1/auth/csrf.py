from hmac import digest
from uuid import UUID

from backend.src.core.config import settings


def csrf_token_for(session_id: UUID) -> str:
    key = settings.csrf_secret.get_secret_value().encode("utf-8")
    return digest(key, b"csrf:" + session_id.bytes, "sha256").hex()
