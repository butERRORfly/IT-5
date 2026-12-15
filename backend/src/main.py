from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles

from backend.src.adapters.entrypoints.api.v1.errors import (
    AuthRequestError,
    auth_request_error_response,
    registration_request_error_response,
    rental_request_error_response,
    request_validation_error_response,
    storage_unavailable_response,
    upload_error_response,
)
from backend.src.adapters.entrypoints.api.v1.routers import api_router
from backend.src.application.exceptions.object_storage import ObjectStorageUnavailable
from backend.src.application.exceptions.registration_request import RegistrationRequestError
from backend.src.application.exceptions.rental_request import RentalRequestError
from backend.src.application.exceptions.upload import UploadError
from backend.src.core.config import settings
from backend.src.infrastructure.database.models import rental_status  # Register the rentals.status FK target.

app = FastAPI(
    title=settings.title,
)
app.add_exception_handler(RentalRequestError, rental_request_error_response)
app.add_exception_handler(RegistrationRequestError, registration_request_error_response)
app.add_exception_handler(ObjectStorageUnavailable, storage_unavailable_response)
app.add_exception_handler(UploadError, upload_error_response)
app.add_exception_handler(AuthRequestError, auth_request_error_response)
app.add_exception_handler(RequestValidationError, request_validation_error_response)

BASE_DIR = Path(__file__).resolve().parent.parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(api_router, prefix="/api/v1")
