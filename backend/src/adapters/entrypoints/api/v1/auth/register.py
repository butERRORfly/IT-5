from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.dependencies import get_register_user
from backend.src.adapters.entrypoints.api.v1.errors import login_conflict_response
from backend.src.adapters.entrypoints.api.v1.schemas.requests.user import (
    UserCreateRequestSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    LOGIN_CONFLICT_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.user import (
    UserCreateResponseSchema,
)
from backend.src.application.exceptions.user import UserAlreadyExists
from backend.src.application.services.register_user import RegisterUser

router = APIRouter(prefix="/auth")


@router.post(
    "/register",
    summary="Регистрация учётной записи",
    response_model=UserCreateResponseSchema,
    status_code=201,
    responses={
        409: LOGIN_CONFLICT_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def register(
        payload: UserCreateRequestSchema,
        service: Annotated[RegisterUser, Depends(get_register_user)],
        request: Request,
) -> UserCreateResponseSchema | JSONResponse:
    try:
        user = service.execute(
            login=payload.login,
            password=payload.password.get_secret_value(),
        )
    except UserAlreadyExists as exc:
        request_id = getattr(request.state, "request_id", None) or str(uuid4())
        return login_conflict_response(exc, request_id)

    return UserCreateResponseSchema(
        id=user.id,
        login=user.login,
        status=user.status.value,
    )
