import re

from datetime import timedelta
from decimal import Decimal

from backend.src.application.exceptions.payment import ExternalPaymentAlreadyUsed
from backend.src.application.exceptions.registration_request import (
    ClientDocumentAlreadyRegistered,
    RegistrationAlreadyApproved,
    RegistrationRequestPending,
)
from backend.src.application.exceptions.user import UserAlreadyExists

SESSION_COOKIE_NAME = "session"

RESPONSE_PATH_API = "/api/v1"

UNIQUE_VIOLATIONS: dict[tuple[str, str], tuple[type[Exception], str]] = {
    ("payments", "uq_payments_external_transaction_id"): (
        ExternalPaymentAlreadyUsed, "Внешний идентификатор операции уже использован",
    ),
    ("users", "users_login_key"): (UserAlreadyExists, "Этот логин уже занят"),
    ("registration_requests", "uq_registration_requests_pending_user"): (
        RegistrationRequestPending,
        "Заявка уже ожидает рассмотрения",
    ),
    ("clients", "uq_clients_passport_number_fingerprint"): (
        ClientDocumentAlreadyRegistered, "Паспорт или удостоверение уже привязаны к клиенту",
    ),
    ("clients", "clients_driver_license_key"): (
        ClientDocumentAlreadyRegistered, "Паспорт или удостоверение уже привязаны к клиенту",
    ),
    ("clients", "clients_user_id_key"): (RegistrationAlreadyApproved, "Профиль клиента уже существует"),
    ("clients", "clients_registration_request_id_key"): (
        RegistrationAlreadyApproved, "Профиль по этой заявке уже существует",
    ),
}

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024

DOCUMENT_SIGNATURES = {
    b"%PDF-": "application/pdf",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
}

DOCUMENT_NUMBER = re.compile(r"[0-9]{10}")
PHONE_NUMBER = re.compile(r"(?:\+[1-9]|8)[0-9]*(?:[ -][0-9]+| ?\([0-9]+\)[0-9]*)*")
SPACE_TRANSLATION = str.maketrans({"\u00a0": " ", "\u202f": " "})

ADMIN_PAGE_SIZE = 30
REGISTRATION_HISTORY_PAGE_SIZE = 30

UPLOAD_TTL = timedelta(hours=1)

DEFAULT_MEDIA_TYPE = "application/octet-stream"

MAX_PRICE = Decimal("9999999999.99")
CENT = Decimal("0.01")
