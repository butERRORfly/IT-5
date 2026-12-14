from hmac import digest
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Request

from backend.src.core.config import settings


def csrf_token_for(session_id: UUID) -> str:
    key = settings.csrf_secret.get_secret_value().encode("utf-8")
    return digest(key, b"csrf:" + session_id.bytes, "sha256").hex()


def is_origin_allowed(request: Request) -> bool:
    target_origin = f"{request.url.scheme}://{request.url.netloc}"
    origin = request.headers.get("origin")
    if origin is not None:
        return origin == target_origin

    referer = request.headers.get("referer")
    if referer is not None:
        try:
            source = urlsplit(referer)
        except ValueError:
            return False
        return f"{source.scheme}://{source.netloc}" == target_origin

    content_type = request.headers.get("content-type", "").split(";", 1)[0]
    return (
        request.headers.get("sec-fetch-site") in (None, "same-origin")
        and content_type.strip().lower() == "application/json"
    )
