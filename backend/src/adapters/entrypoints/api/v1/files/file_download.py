import re
from mimetypes import guess_extension

from fastapi import Response

from backend.src.infrastructure.constants.constants import DOCUMENT_SIGNATURES, DEFAULT_MEDIA_TYPE

FILE_DOWNLOAD_RESPONSE = {
    "content": {
        media_type: {"schema": {"type": "string", "format": "binary"}}
        for media_type in (*DOCUMENT_SIGNATURES.values(), DEFAULT_MEDIA_TYPE)
    },
}


def file_download_response(filename_stem: str, content: bytes) -> Response:
    media_type = next(
        (media_type for signature, media_type in DOCUMENT_SIGNATURES.items() if content.startswith(signature)),
        DEFAULT_MEDIA_TYPE,
    )
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]", "_", filename_stem) or "document"
    filename = safe_stem + (guess_extension(media_type) or ".bin")
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
