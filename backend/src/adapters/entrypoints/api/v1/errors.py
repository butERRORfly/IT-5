from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import ApiErrorSchema
from backend.src.application.exceptions.fleet import (
    CarAlreadyDisposed,
    CarHasObligations,
    FleetFileNotFound,
    InvalidCarDocuments,
    InvalidCarInspection,
    InvalidCarState,
    PlateAlreadyExists,
    VinAlreadyExists,
)
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.payment import (
    PaymentAlreadyConfirmed,
    PaymentNotFound,
    PaymentPending,
    PaymentReceiptConflict,
)
from backend.src.application.exceptions.registration_request import (
    ClientDocumentAlreadyRegistered,
    DuplicateRegistrationDocuments,
    InvalidRegistrationDecision,
    InvalidRegistrationDocument,
    InvalidRegistrationDocumentSet,
    RegistrationAlreadyApproved,
    RegistrationDecisionConflict,
    RegistrationDocumentAlreadyUsed,
    RegistrationDocumentNotFound,
    RegistrationRequestError,
    RegistrationRequestNotFound,
    RegistrationRequestPending,
)
from backend.src.application.exceptions.rental_operation import (
    InspectionDocumentNotFound,
    InvalidRentalEventTime,
    InvalidReturnEventTime,
    PickupAlreadyRecorded,
    PickupIdentityNotVerified,
    PickupInspectionFailed,
    PickupLocationMismatch,
    RentalDiscrepanciesUnresolved,
    RentalPaymentNotConfirmed,
    RentalReceiptNotFound,
    RentalResolutionNoteRequired,
    RentalReturnNotRecorded,
    ReturnAlreadyRecorded,
    ReturnMileageBelowPickup,
    ReturnPickupNotRecorded,
)
from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPeriod,
    InvalidRentalPrice,
    InvalidRentalState,
    LocationNotFound,
    RentalAlreadyExists,
    RentalAlreadySigned,
    RentalContractUnavailable,
    RentalNotFound,
    RentalRequestCannotBeCancelled,
    RentalRequestError,
    RentalRequestNotApproved,
    RentalRequestNotFound,
    ReservationConflict,
)
from backend.src.application.exceptions.upload import (
    InvalidUploadFile,
    UploadError,
    UploadNotFound,
    UploadPurposeForbidden,
    UploadPurposeMismatch,
)
from backend.src.application.exceptions.user import InvalidCredentials, UserAlreadyExists


class AuthRequestError(Exception):
    pass


class SessionRequired(AuthRequestError):
    pass


class InvalidRequestOrigin(AuthRequestError):
    pass


class InvalidCsrfToken(AuthRequestError):
    pass


class AdminRequired(AuthRequestError):
    pass


_AUTH_REQUEST_ERRORS: dict[type[AuthRequestError], tuple[int, str, str]] = {
    SessionRequired: (401, "AUTHENTICATION_REQUIRED", "Требуется активная сессия"),
    InvalidCsrfToken: (403, "INVALID_CSRF_TOKEN", "Некорректный CSRF-токен"),
    AdminRequired: (403, "ADMIN_REQUIRED", "Требуется роль администратора"),
}

_REGISTRATION_REQUEST_ERRORS: dict[type[RegistrationRequestError], tuple[int, str, str]] = {
    RegistrationRequestPending: (409, "REGISTRATION_ALREADY_PENDING", "Заявка уже ожидает рассмотрения"),
    RegistrationAlreadyApproved: (409, "CLIENT_ALREADY_EXISTS", "У пользователя уже есть одобренный профиль клиента"),
    RegistrationRequestNotFound: (404, "REGISTRATION_REQUEST_NOT_FOUND", "Анкета не найдена"),
    RegistrationDocumentNotFound: (404, "REGISTRATION_DOCUMENT_NOT_FOUND", "Документ не найден"),
    RegistrationDecisionConflict: (409, "REGISTRATION_ALREADY_REVIEWED", "По анкете уже принято решение"),
    RegistrationDocumentAlreadyUsed: (
        409,
        "REGISTRATION_DOCUMENT_ALREADY_USED",
        "Паспорт или водительское удостоверение уже указаны в другой анкете",
    ),
    ClientDocumentAlreadyRegistered: (
        409,
        "CLIENT_DOCUMENT_ALREADY_REGISTERED",
        "Паспорт или водительское удостоверение уже привязаны к клиенту",
    ),
    InvalidRegistrationDecision: (
        422,
        "INVALID_REGISTRATION_DECISION",
        "Укажите причину только для отказа, до 500 символов",
    ),
    InvalidRegistrationDocument: (
        422,
        "INVALID_REGISTRATION_DOCUMENT",
        "Приложите непустой файл PDF, PNG или JPEG размером до 5 МБ",
    ),
    InvalidRegistrationDocumentSet: (
        422,
        "INVALID_REGISTRATION_DOCUMENT_SET",
        "Приложите паспорт и водительское удостоверение",
    ),
    DuplicateRegistrationDocuments: (
        422,
        "DUPLICATE_REGISTRATION_DOCUMENTS",
        "Приложите разные файлы для паспорта и водительского удостоверения",
    ),
}

_UPLOAD_ERRORS: dict[type[UploadError], tuple[int, str, str]] = {
    UploadNotFound: (404, "UPLOAD_NOT_FOUND", "Загрузка не найдена или срок её действия истёк"),
    UploadPurposeMismatch: (422, "UPLOAD_PURPOSE_MISMATCH", "Назначение загрузки не соответствует документу"),
    UploadPurposeForbidden: (403, "UPLOAD_PURPOSE_FORBIDDEN", "Нет доступа к этой категории загрузок"),
    InvalidUploadFile: (422, "INVALID_UPLOAD_FILE", "Формат файла не разрешён для этой категории или превышен лимит 5 МБ"),
}

_RENTAL_REQUEST_ERRORS: dict[type[RentalRequestError], tuple[int, str, str]] = {
    PickupAlreadyRecorded: (409, "PICKUP_ALREADY_RECORDED", "Выдача автомобиля уже зафиксирована"),
    PickupIdentityNotVerified: (422, "IDENTITY_NOT_VERIFIED", "Подтвердите проверку личности и водительского удостоверения"),
    PickupInspectionFailed: (422, "PICKUP_INSPECTION_FAILED", "Для выдачи автомобиль должен успешно пройти осмотр"),
    PickupLocationMismatch: (409, "PICKUP_LOCATION_MISMATCH", "Автомобиль не находится в плановой точке выдачи"),
    RentalPaymentNotConfirmed: (409, "PAYMENT_NOT_CONFIRMED", "Для выдачи требуется подтверждённая оплата полной стоимости"),
    InvalidRentalEventTime: (422, "INVALID_EVENT_TIME", "Время выдачи должно быть после оформления договора и не позже текущего времени"),
    ReturnAlreadyRecorded: (409, "RETURN_ALREADY_RECORDED", "Возврат автомобиля уже зафиксирован"),
    ReturnPickupNotRecorded: (409, "PICKUP_NOT_RECORDED", "Для возврата необходимы факт выдачи и однозначный осмотр при выдаче"),
    InvalidReturnEventTime: (422, "INVALID_EVENT_TIME", "Время возврата должно быть не раньше выдачи и не позже текущего времени"),
    ReturnMileageBelowPickup: (422, "MILEAGE_BELOW_PICKUP", "Пробег при возврате не может быть меньше пробега при выдаче"),
    RentalReturnNotRecorded: (409, "RETURN_NOT_RECORDED", "Для закрытия необходимо зафиксировать возврат автомобиля"),
    RentalDiscrepanciesUnresolved: (409, "DISCREPANCIES_UNRESOLVED", "Подтвердите сверку договора и разрешение расхождений"),
    RentalResolutionNoteRequired: (422, "RESOLUTION_NOTE_REQUIRED", "Укажите пояснение по расхождениям при возврате"),
    RentalReceiptNotFound: (404, "RENTAL_RECEIPT_NOT_FOUND", "Квитанция по договору не найдена"),
    InspectionDocumentNotFound: (404, "INSPECTION_DOCUMENT_NOT_FOUND", "Вложение осмотра не найдено"),
    PaymentNotFound: (404, "PAYMENT_NOT_FOUND", "Попытка оплаты не найдена"),
    PaymentPending: (409, "PAYMENT_PENDING", "Сначала выполните сверку незавершённой оплаты"),
    PaymentAlreadyConfirmed: (409, "PAYMENT_ALREADY_CONFIRMED", "Оплата уже подтверждена"),
    PaymentReceiptConflict: (409, "PAYMENT_RECEIPT_CONFLICT", "Квитанцию нельзя привязать к платежу"),
    VinAlreadyExists: (409, "VIN_ALREADY_EXISTS", "Автомобиль с таким VIN уже существует"),
    PlateAlreadyExists: (409, "PLATE_ALREADY_EXISTS", "Государственный номер уже используется"),
    CarAlreadyDisposed: (409, "CAR_ALREADY_DISPOSED", "Выбытие автомобиля уже оформлено"),
    CarHasObligations: (409, "CAR_HAS_OBLIGATIONS", "Изменению препятствуют действующие обязательства по аренде"),
    InvalidCarState: (409, "INVALID_CAR_STATE", "Операция недоступна в текущем состоянии автомобиля"),
    InvalidCarDocuments: (422, "INVALID_CAR_DOCUMENTS", "Приложите разные файлы СТС, ПТС и страхового полиса"),
    InvalidCarInspection: (422, "INVALID_CAR_INSPECTION", "Проверьте время осмотра и пробег относительно предыдущего"),
    FleetFileNotFound: (404, "FLEET_FILE_NOT_FOUND", "Документ автомобиля не найден"),
    ClientApprovalRequired: (403, "CLIENT_APPROVAL_REQUIRED", "Требуется одобренный профиль клиента"),
    InvalidRentalPeriod: (422, "INVALID_PERIOD", "Укажите даты со смещением и окончание позже начала"),
    CarNotFound: (404, "CAR_NOT_FOUND", "Автомобиль не найден"),
    LocationNotFound: (404, "LOCATION_NOT_FOUND", "Локация не найдена"),
    RentalRequestNotFound: (404, "RENTAL_REQUEST_NOT_FOUND", "Заявка на аренду не найдена"),
    RentalAlreadyExists: (409, "RENTAL_ALREADY_EXISTS", "По заявке уже оформлен договор"),
    RentalContractUnavailable: (
        409, "RENTAL_CONTRACT_UNAVAILABLE", "Договор недоступен для скачивания",
    ),
    InvalidRentalState: (409, "INVALID_RENTAL_STATE", "Операция недоступна для текущего состояния договора"),
    RentalAlreadySigned: (409, "ALREADY_SIGNED", "Договор уже подписан"),
    ReservationConflict: (409, "RESERVATION_CONFLICT", "Автомобиль недоступен на согласованных условиях"),
    RentalNotFound: (404, "RENTAL_NOT_FOUND", "Договор аренды не найден"),
    RentalRequestNotApproved: (
        409, "INVALID_RENTAL_STATE", "Договор можно создать только по одобренной заявке",
    ),
    InvalidRentalPrice: (
        409, "INVALID_RENTAL_PRICE", "Тариф или стоимость выходят за допустимые пределы",
    ),
    RentalRequestCannotBeCancelled: (
        409,
        "RENTAL_REQUEST_NOT_CANCELLABLE",
        "Заявку в текущем статусе нельзя отменить",
    ),
}


def auth_request_error_response(request: Request, error: AuthRequestError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    if isinstance(error, InvalidRequestOrigin):
        return invalid_origin_response(request_id)
    status_code, code, message = _AUTH_REQUEST_ERRORS[type(error)]
    return _error_response(status_code, code, message, request_id)


def rental_request_error_response(request: Request, error: RentalRequestError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    status_code, code, message = _RENTAL_REQUEST_ERRORS[type(error)]
    field = getattr(error, "field", None)
    return _error_response(status_code, code, message, request_id, field)


def registration_request_error_response(request: Request, error: RegistrationRequestError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    status_code, code, message = _REGISTRATION_REQUEST_ERRORS[type(error)]
    field = None
    if isinstance(error, InvalidRegistrationDocument):
        field = error.field
    elif isinstance(error, DuplicateRegistrationDocuments):
        field = "driver_license_document"
    return _error_response(status_code, code, message, request_id, field)


def storage_unavailable_response(request: Request, error: ObjectStorageUnavailable) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    return _error_response(
        503, "DOCUMENT_STORAGE_UNAVAILABLE", "Хранилище документов временно недоступно", request_id,
    )


def database_not_ready_response(request: Request) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    return _error_response(503, "DATABASE_NOT_READY", "База данных недоступна или миграции не актуальны", request_id)


def upload_error_response(request: Request, error: UploadError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    status_code, code, message = _UPLOAD_ERRORS[type(error)]
    return _error_response(status_code, code, message, request_id, "file" if isinstance(error, InvalidUploadFile) else None)


def request_validation_error_response(
        request: Request,
        error: RequestValidationError,
) -> JSONResponse:
    first_error = error.errors()[0]
    location = first_error["loc"][1:]
    field = None
    if location and isinstance(location[0], str):
        field = ".".join(str(part) for part in location)
    message = "Проверьте данные запроса"
    code = "VALIDATION_ERROR"
    if first_error["type"].startswith("registration_invalid_"):
        message = first_error["msg"]
    elif first_error["type"] == "invalid_payment_method":
        code = "INVALID_PAYMENT_METHOD"
        message = first_error["msg"]
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    return _error_response(
        status_code=422,
        code=code,
        message=message,
        request_id=request_id,
        field=field,
    )


def login_conflict_response(
        error: UserAlreadyExists,
        request_id: str,
) -> JSONResponse:
    return _error_response(
        status_code=409,
        code="LOGIN_ALREADY_EXISTS",
        message=str(error),
        request_id=request_id,
        field="login",
    )


def invalid_credentials_response(
        error: InvalidCredentials,
        request_id: str,
) -> JSONResponse:
    return _error_response(
        status_code=401,
        code="INVALID_CREDENTIALS",
        message=str(error),
        request_id=request_id,
    )


def invalid_origin_response(request_id: str) -> JSONResponse:
    return _error_response(
        status_code=403,
        code="ORIGIN_NOT_ALLOWED",
        message="Источник запроса не разрешён",
        request_id=request_id,
    )


def _error_response(
        status_code: int,
        code: str,
        message: str,
        request_id: str,
        field: str | None = None,
) -> JSONResponse:
    content = ApiErrorSchema(code=code, message=message, request_id=request_id, field=field)
    return JSONResponse(
        status_code=status_code,
        content=content.model_dump(exclude_none=True),
        headers={"X-Request-ID": request_id},
    )
