from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_rental_service,
    get_required_session,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    ACCESS_FORBIDDEN_RESPONSE,
    AUTHENTICATION_REQUIRED_RESPONSE,
    RENTAL_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental import RentalResponseSchema
from backend.src.application.services.rental import RentalService
from backend.src.domain.rental import Rental
from backend.src.domain.user import User

router = APIRouter(prefix="/rentals")


@router.get(
    "/{id}",
    response_model=RentalResponseSchema,
    responses={
        401: AUTHENTICATION_REQUIRED_RESPONSE,
        403: ACCESS_FORBIDDEN_RESPONSE,
        404: RENTAL_NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_rental(
        id: UUID,
        session: Annotated[tuple[User, UUID], Depends(get_required_session)],
        service: Annotated[RentalService, Depends(get_rental_service)],
) -> Rental:
    user, _ = session
    return service.get(user.id, id)
