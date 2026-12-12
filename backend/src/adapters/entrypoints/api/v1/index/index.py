from fastapi import APIRouter, Request, Response
from fastapi.templating import Jinja2Templates
from backend.src.core.config import settings

router = APIRouter()
templates = Jinja2Templates(directory=str(settings.templates_directory))


@router.get("/home")
def index(request: Request) -> Response:
    return templates.TemplateResponse(request, "base.html")
