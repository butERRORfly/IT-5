from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

from backend.src.application.exceptions.rental_request import (
    CarNotFound,
    ClientApprovalRequired,
    InvalidRentalPeriod,
    LocationNotFound,
    RentalAlreadyExists,
    RentalRequestError,
    RentalRequestNotFound,
)
from backend.src.application.exceptions.user import InvalidCredentials, UserAlreadyExists


class RentalRequestSessionRequired(RentalRequestError):
    pass


class RentalRequestOriginError(RentalRequestError):
    pass


class RentalRequestCsrfError(RentalRequestError):
    pass


_RENTAL_REQUEST_ERRORS: dict[type[RentalRequestError], tuple[int, str, str]] = {
    RentalRequestSessionRequired: (401, "AUTHENTICATION_REQUIRED", "Требуется активная сессия"),
    RentalRequestCsrfError: (403, "INVALID_CSRF_TOKEN", "Некорректный CSRF-токен"),
    ClientApprovalRequired: (403, "CLIENT_APPROVAL_REQUIRED", "Требуется одобренный профиль клиента"),
    InvalidRentalPeriod: (422, "INVALID_PERIOD", "Укажите даты со смещением и окончание позже начала"),
    CarNotFound: (404, "CAR_NOT_FOUND", "Автомобиль не найден"),
    LocationNotFound: (404, "LOCATION_NOT_FOUND", "Локация не найдена"),
    RentalRequestNotFound: (404, "RENTAL_REQUEST_NOT_FOUND", "Заявка на аренду не найдена"),
    RentalAlreadyExists: (409, "RENTAL_ALREADY_EXISTS", "По заявке уже оформлен договор"),
}


def rental_request_error_response(request: Request, error: RentalRequestError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    if isinstance(error, RentalRequestOriginError):
        return invalid_origin_response(request_id)
    status_code, code, message = _RENTAL_REQUEST_ERRORS[type(error)]
    field = error.field if isinstance(error, LocationNotFound) else None
    return _error_response(status_code, code, message, request_id, field)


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
    content = {"code": code, "message": message, "request_id": request_id}
    if field is not None:
        content["field"] = field
    return JSONResponse(
        status_code=status_code,
        content=content,
        headers={"X-Request-ID": request_id},
    )
