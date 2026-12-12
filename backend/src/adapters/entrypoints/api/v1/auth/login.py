from typing import Annotated
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for
from backend.src.adapters.entrypoints.api.v1.dependencies import get_login_user
from backend.src.adapters.entrypoints.api.v1.errors import (
    invalid_credentials_response,
    invalid_origin_response,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.user import (
    UserLoginRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.user import (
    UserLoginResponseSchema,
)
from backend.src.application.exceptions.user import InvalidCredentials
from backend.src.application.services.login_user import LoginUser
from backend.src.infrastructure.constants.constants import SESSION_COOKIE_NAME

router = APIRouter(prefix="/auth")


@router.post(
    "/login",
    response_model=UserLoginResponseSchema,
    status_code=200,
    responses={
        401: {"description": "Неверные учётные данные"},
        403: {"description": "Источник запроса не разрешён"},
    },
)
def login(
        payload: UserLoginRequestSchema,
        service: Annotated[LoginUser, Depends(get_login_user)],
        request: Request,
        response: Response,
) -> UserLoginResponseSchema | JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    if not _is_origin_allowed(request):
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
        path="/api/v1",
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = request_id

    return UserLoginResponseSchema(
        user_id=result.user_id,
        roles=list(result.roles),
        can_rent=False,
        expires_at=result.expires_at,
        csrf_token=csrf_token_for(result.session_id),
    )


def _is_origin_allowed(request: Request) -> bool:
    target_origin = f"{request.url.scheme}://{request.url.netloc}"
    origin = request.headers.get("origin")
    if origin is not None:
        return origin == target_origin

    referer = request.headers.get("referer")
    if referer is not None:
        try:
            source = urlsplit(referer)
        except ValueError:
            return False
        return f"{source.scheme}://{source.netloc}" == target_origin

    content_type = request.headers.get("content-type", "").split(";", 1)[0]
    return (
        request.headers.get("sec-fetch-site") in (None, "same-origin")
        and content_type.strip().lower() == "application/json"
    )
