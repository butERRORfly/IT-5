from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import get_logout_user, get_required_session
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
)
from backend.src.application.services.logout_user import LogoutUser
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import RESPONSE_PATH_API, SESSION_COOKIE_NAME

router = APIRouter(prefix="/auth")


@router.post(
    "/logout",
    summary="Завершение текущей сессии",
    status_code=204,
    response_class=Response,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
    },
)
def logout(
        request: Request,
        current_session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[LogoutUser, Depends(get_logout_user)],
) -> Response:
    _, session_id = current_session
    require_csrf(request, session_id)
    service.execute(session_id)

    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path=RESPONSE_PATH_API,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return response
