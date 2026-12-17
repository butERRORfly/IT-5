import re

from datetime import timedelta
from decimal import Decimal
from os import environ
from pathlib import Path

from backend.src.application.exceptions.fleet import CarAlreadyDisposed, PlateAlreadyExists, VinAlreadyExists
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
    ("cars", "cars_vin_key"): (VinAlreadyExists, "VIN уже существует"),
    ("cars", "cars_license_plate_key"): (PlateAlreadyExists, "Государственный номер уже используется"),
    ("car_disposals", "car_disposals_car_id_key"): (CarAlreadyDisposed, "Выбытие уже оформлено"),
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

AUTHENTICATION_REQUIRED_DESCRIPTION = "Требуется активная сессия"
ACCESS_FORBIDDEN_DESCRIPTION = "Доступ запрещён"
RENTAL_NOT_FOUND_DESCRIPTION = "Договор аренды не найден"
VALIDATION_ERROR_DESCRIPTION = "Ошибка валидации запроса"

FLEET_AUTH_ERROR_DESCRIPTIONS = {
    401: AUTHENTICATION_REQUIRED_DESCRIPTION,
    403: ACCESS_FORBIDDEN_DESCRIPTION,
}
FLEET_NOT_FOUND_DESCRIPTION = "Автомобиль, локация или документ не найдены"
FLEET_CONFLICT_DESCRIPTION = "Дубликат или конфликт с текущим состоянием автопарка"

PAYMENT_ERROR_DESCRIPTIONS = {
    401: AUTHENTICATION_REQUIRED_DESCRIPTION,
    403: ACCESS_FORBIDDEN_DESCRIPTION,
    404: RENTAL_NOT_FOUND_DESCRIPTION,
    422: VALIDATION_ERROR_DESCRIPTION,
}
PAYMENT_CONFLICT_DESCRIPTION = "Состояние договора не позволяет оплатить его"
PAYMENT_RECONCILE_NOT_FOUND_DESCRIPTION = "Договор или платёж не найдены"
PAYMENT_EXISTING_ATTEMPT_DESCRIPTION = "Существующая незавершённая попытка"

PAYMENT_SIMULATOR_MODE = environ.get("PAYMENT_SIMULATOR_MODE", "success")
PAYMENT_SIMULATOR_DB_PATH = Path(environ.get("PAYMENT_SIMULATOR_DB_PATH", "/data/payments.sqlite3"))
PAYMENT_SIMULATOR_RESPONSE_DELAY_SECONDS = environ.get("PAYMENT_SIMULATOR_RESPONSE_DELAY_SECONDS", "10")
