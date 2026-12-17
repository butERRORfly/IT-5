from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_current_user_or_none,
    get_registration_review_service,
)
from backend.src.adapters.entrypoints.api.v1.templates import render_page
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.domain.user import User
from backend.src.infrastructure.constants.constants import REGISTRATION_HISTORY_PAGE_SIZE

router = APIRouter(prefix="/users/registration-requests", include_in_schema=False)


@router.get("", summary="Страница истории регистрационных анкет пользователя")
def registration_history_page(
        request: Request,
        user: Annotated[User | None, Depends(get_current_user_or_none)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
        page: Annotated[int, Query(ge=1)] = 1,
) -> Response:
    if user is None:
        return RedirectResponse(request.url_for("login_page").path, status_code=303)

    registrations, total = service.list_owned(user.id, page, REGISTRATION_HISTORY_PAGE_SIZE)
    return render_page(
        request,
        "users/registration_history.html",
        user,
        registrations=registrations,
        page=page,
        has_next=page * REGISTRATION_HISTORY_PAGE_SIZE < total,
    )


@router.get("/{request_id}", summary="Страница регистрационной анкеты пользователя")
def own_registration_request_page(
        request_id: UUID,
        request: Request,
        user: Annotated[User | None, Depends(get_current_user_or_none)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> Response:
    if user is None:
        return RedirectResponse(request.url_for("login_page").path, status_code=303)

    return render_page(
        request,
        "users/registration_request.html",
        user,
        registration=service.get_owned(request_id, user.id),
    )
