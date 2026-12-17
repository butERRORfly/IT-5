from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for
from backend.src.adapters.entrypoints.api.v1.dependencies import get_admin_session, get_registration_review_service
from backend.src.adapters.entrypoints.api.v1.templates import render_page
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.domain.registration_request import RegistrationRequestStatus
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import ADMIN_PAGE_SIZE

router = APIRouter(prefix="/admin/review/registration-requests", include_in_schema=False)



@router.get("", summary="Страница очереди регистрационных анкет")
def registration_queue_page(
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        status: RegistrationRequestStatus = RegistrationRequestStatus.PENDING,
        offset: Annotated[int, Query(ge=0)] = 0,
) -> Response:
    user, _ = session
    requests = service.list_by_status(status, ADMIN_PAGE_SIZE + 1, offset)
    return render_page(
        request,
        "admin/registration_queue.html",
        user,
        requests=requests[:ADMIN_PAGE_SIZE],
        status=status,
        previous_offset=max(0, offset - ADMIN_PAGE_SIZE) if offset else None,
        next_offset=offset + ADMIN_PAGE_SIZE if len(requests) > ADMIN_PAGE_SIZE else None,
    )


@router.get("/{request_id}", summary="Страница рассмотрения регистрационной анкеты")
def registration_review_page(
        request_id: UUID,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> Response:
    user, session_id = session
    return render_page(
        request,
        "admin/registration_review.html",
        user,
        registration=service.get(request_id),
        csrf_token=csrf_token_for(session_id),
    )
