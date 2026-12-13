from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_rental_request_service,
    get_rental_request_user,
)
from backend.src.adapters.entrypoints.api.v1.schemas.requests.rental_request import (
    RentalRequestCreateSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.rental_request import (
    RentalRequestResponseSchema,
)
from backend.src.application.services.rental_request import RentalRequestService
from backend.src.domain.rental_request import RentalRequest
from backend.src.domain.user import User

router = APIRouter(prefix="/rental-requests", tags=["Заявки на аренду"])


@router.post("", response_model=RentalRequestResponseSchema, status_code=201)
def submit_rental_request(
    payload: RentalRequestCreateSchema,
    user: Annotated[User, Depends(get_rental_request_user)],
    service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.submit(
        user_id=user.id,
        car_id=payload.car_id,
        pickup_location_id=payload.pickup_location_id,
        return_location_id=payload.return_location_id,
        requested_start_at=payload.requested_start_at,
        requested_end_at=payload.requested_end_at,
    )


@router.get("/{id}", response_model=RentalRequestResponseSchema)
def get_rental_request(
    id: UUID,
    user: Annotated[User, Depends(get_rental_request_user)],
    service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.get(user.id, id)


@router.post("/{id}/cancel", response_model=RentalRequestResponseSchema)
def cancel_rental_request(
    id: UUID,
    user: Annotated[User, Depends(get_rental_request_user)],
    service: Annotated[RentalRequestService, Depends(get_rental_request_service)],
) -> RentalRequest:
    return service.cancel(user.id, id)
