from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for, is_origin_allowed
from backend.src.adapters.entrypoints.api.v1.dependencies import get_login_user
from backend.src.adapters.entrypoints.api.v1.errors import (
    invalid_credentials_response,
    invalid_origin_response,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.user import (
    UserLoginRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    INVALID_CREDENTIALS_RESPONSE,
    ORIGIN_NOT_ALLOWED_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.user import (
    UserLoginResponseSchema,
)
from backend.src.application.exceptions.user import InvalidCredentials
from backend.src.application.services.login_user import LoginUser
from backend.src.infrastructure.constants.constants import SESSION_COOKIE_NAME, RESPONSE_PATH_API

router = APIRouter(prefix="/auth")


@router.post(
    "/login",
    summary="Вход в учётную запись",
    response_model=UserLoginResponseSchema,
    status_code=200,
    responses={
        401: INVALID_CREDENTIALS_RESPONSE,
        403: ORIGIN_NOT_ALLOWED_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def login(
        payload: UserLoginRequestSchema,
        service: Annotated[LoginUser, Depends(get_login_user)],
        request: Request,
        response: Response,
) -> UserLoginResponseSchema | JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    if not is_origin_allowed(request):
        return invalid_origin_response(request_id)

    try:
        result = service.execute(
            login=payload.login,
            password=payload.password.get_secret_value(),
        )
    except InvalidCredentials as exc:
        return invalid_credentials_response(exc, request_id)

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=result.token,
        expires=result.expires_at,
        path=RESPONSE_PATH_API,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = request_id

    return UserLoginResponseSchema(
        user_id=result.user_id,
        roles=list(result.roles),
        can_rent=result.can_rent,
        expires_at=result.expires_at,
        csrf_token=csrf_token_for(result.session_id),
    )
