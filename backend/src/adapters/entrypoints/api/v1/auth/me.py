from typing import Annotated

from fastapi import APIRouter, Depends, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for
from backend.src.adapters.entrypoints.api.v1.dependencies import get_required_user_context
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import AUTHENTICATION_REQUIRED_RESPONSE
from backend.src.adapters.entrypoints.api.v1.schemas.responses.user import CurrentUserResponseSchema
from backend.src.application.services.get_current_user import CurrentUserContext

router = APIRouter(prefix="/auth")


@router.get("/me", summary="Текущий пользователь и его права", responses={401: AUTHENTICATION_REQUIRED_RESPONSE})
def read_current_user(
        response: Response,
        context: Annotated[CurrentUserContext, Depends(get_required_user_context)],
) -> CurrentUserResponseSchema:
    response.headers["Cache-Control"] = "no-store"
    return CurrentUserResponseSchema(
        user_id=context.user.id,
        login=context.user.login,
        roles=list(context.roles),
        can_rent=context.can_rent,
        expires_at=context.expires_at,
        csrf_token=csrf_token_for(context.session_id),
    )
