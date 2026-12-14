import re

from backend.src.application.exceptions.registration_request import RegistrationRequestPending
from backend.src.application.exceptions.user import UserAlreadyExists

SESSION_COOKIE_NAME = "session"

RESPONSE_PATH_API = "/api/v1"

UNIQUE_VIOLATIONS: dict[tuple[str, str], tuple[type[Exception], str]] = {
    ("users", "users_login_key"): (UserAlreadyExists, "Этот логин уже занят"),
    ("registration_requests", "uq_registration_requests_pending_user"): (
        RegistrationRequestPending,
        "Заявка уже ожидает рассмотрения",
    ),
}

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024

DOCUMENT_SIGNATURES = {
    b"%PDF-": "application/pdf",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
}

DOCUMENT_NUMBER = re.compile(r"([0-9]{2}) ?([0-9]{2}) ?([0-9]{6})")
PHONE_NUMBER = re.compile(r"(?:\+[1-9]|8)[0-9]*(?:[ -][0-9]+| ?\([0-9]+\)[0-9]*)*")
SPACE_TRANSLATION = str.maketrans({"\u00a0": " ", "\u202f": " "})
