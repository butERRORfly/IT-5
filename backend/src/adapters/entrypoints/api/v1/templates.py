from fastapi import Request, Response
from fastapi.templating import Jinja2Templates

from backend.src.core.config import settings
from backend.src.domain.user import User

templates = Jinja2Templates(directory=str(settings.templates_directory))


def render_page(
        request: Request,
        template_name: str,
        current_user: User | None,
        **context: object,
) -> Response:
    return templates.TemplateResponse(
        request,
        template_name,
        {"current_login": current_user.login if current_user else None, **context},
        headers={"Cache-Control": "no-store"},
    )
