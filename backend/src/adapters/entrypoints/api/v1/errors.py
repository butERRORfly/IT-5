from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import ApiErrorSchema
from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPeriod,
    LocationNotFound,
    RentalAlreadyExists,
    RentalRequestCannotBeCancelled,
    RentalRequestError,
    RentalRequestNotFound,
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


_AUTH_REQUEST_ERRORS: dict[type[AuthRequestError], tuple[int, str, str]] = {
    SessionRequired: (401, "AUTHENTICATION_REQUIRED", "Требуется активная сессия"),
    InvalidCsrfToken: (403, "INVALID_CSRF_TOKEN", "Некорректный CSRF-токен"),
}


_RENTAL_REQUEST_ERRORS: dict[type[RentalRequestError], tuple[int, str, str]] = {
    ClientApprovalRequired: (403, "CLIENT_APPROVAL_REQUIRED", "Требуется одобренный профиль клиента"),
    InvalidRentalPeriod: (422, "INVALID_PERIOD", "Укажите даты со смещением и окончание позже начала"),
    CarNotFound: (404, "CAR_NOT_FOUND", "Автомобиль не найден"),
    LocationNotFound: (404, "LOCATION_NOT_FOUND", "Локация не найдена"),
    RentalRequestNotFound: (404, "RENTAL_REQUEST_NOT_FOUND", "Заявка на аренду не найдена"),
    RentalAlreadyExists: (409, "RENTAL_ALREADY_EXISTS", "По заявке уже оформлен договор"),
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
    field = error.field if isinstance(error, (InvalidRentalPeriod, LocationNotFound)) else None
    return _error_response(status_code, code, message, request_id, field)


def request_validation_error_response(
        request: Request,
        error: RequestValidationError,
) -> JSONResponse:
    location = error.errors()[0]["loc"][1:]
    field = None
    if location and isinstance(location[0], str):
        field = ".".join(str(part) for part in location)
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    return _error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Проверьте данные запроса",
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
