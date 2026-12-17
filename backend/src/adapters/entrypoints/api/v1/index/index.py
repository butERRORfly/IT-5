from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from backend.src.adapters.entrypoints.api.v1.dependencies import get_current_user_or_none
from backend.src.adapters.entrypoints.api.v1.templates import render_page
from backend.src.domain.user import User

router = APIRouter()


@router.get("/home", summary="Главная страница сервиса аренды")
def index(
        request: Request,
        current_user: Annotated[User | None, Depends(get_current_user_or_none)],
) -> Response:
    return render_page(request, "base.html", current_user)
