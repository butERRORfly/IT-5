from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse

from backend.src.adapters.entrypoints.api.v1.auth.csrf import csrf_token_for
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_current_session_or_none,
    get_current_user_or_none,
    get_registration_review_service,
    has_admin_role,
)
from backend.src.adapters.entrypoints.api.v1.templates import render_page
from backend.src.application.services.registration_review import RegistrationReviewService
from backend.src.domain.user import User

router = APIRouter(include_in_schema=False)


@router.get("/auth/login", summary="Страница входа")
def login_page(
        request: Request,
        current_user: Annotated[User | None, Depends(get_current_user_or_none)],
) -> Response:
    if current_user is not None:
        return RedirectResponse(request.url_for("profile_page").path, status_code=303)
    return render_page(
        request,
        "auth/login.html",
        current_user,
        registered=request.query_params.get("registered") == "1",
    )


@router.get("/auth/register", summary="Страница регистрации")
def registration_page(
        request: Request,
        current_user: Annotated[User | None, Depends(get_current_user_or_none)],
) -> Response:
    if current_user is not None:
        return RedirectResponse(request.url_for("profile_page").path, status_code=303)
    return render_page(request, "auth/registration.html", current_user)


@router.get("/users/profile", summary="Страница профиля пользователя")
def profile_page(
        request: Request,
        current_session: Annotated[tuple[User, UUID] | None, Depends(get_current_session_or_none)],
        service: Annotated[RegistrationReviewService, Depends(get_registration_review_service)],
) -> Response:
    if current_session is None:
        return RedirectResponse(request.url_for("login_page").path, status_code=303)
    current_user, session_id = current_session
    registration = service.latest_for_user(current_user.id)
    return render_page(
        request,
        "users/profile.html",
        current_user,
        csrf_token=csrf_token_for(session_id),
        registration=registration,
        registration_documents=service.list_owned_documents(registration.id, current_user.id) if registration else [],
        is_admin=has_admin_role(current_user.id),
    )
