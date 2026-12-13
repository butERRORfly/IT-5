from pathlib import Path
from fastapi import FastAPI
from backend.src.adapters.entrypoints.api.v1.errors import rental_request_error_response
from backend.src.adapters.entrypoints.api.v1.routers import api_router
from backend.src.application.exceptions.rental_request import RentalRequestError
from backend.src.core.config import settings
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title=settings.title,
)
app.add_exception_handler(RentalRequestError, rental_request_error_response)

BASE_DIR = Path(__file__).resolve().parent.parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(api_router, prefix="/api/v1")
