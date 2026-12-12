from fastapi.responses import JSONResponse

from backend.src.application.exceptions.user import InvalidCredentials, UserAlreadyExists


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
