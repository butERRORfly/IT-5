from fastapi.responses import JSONResponse

from backend.src.application.exceptions.user import UserAlreadyExists


def login_conflict_response(
        error: UserAlreadyExists,
        request_id: str,
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "code": "LOGIN_ALREADY_EXISTS",
            "message": str(error),
            "field": "login",
            "request_id": request_id,
        },
        headers={"X-Request-ID": request_id},
    )
