from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.src.adapters.entrypoints.api.v1.dependencies import get_registration_storage
from backend.src.adapters.entrypoints.api.v1.errors import database_not_ready_response
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    DATABASE_NOT_READY_RESPONSE,
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
)
from backend.src.infrastructure.database.readiness import is_database_ready
from backend.src.infrastructure.storage.s3 import S3ObjectStorage

router = APIRouter()


@router.get("/health/live", summary="Проверка работы приложения")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get(
    "/health/ready",
    summary="Проверка готовности базы данных",
    response_model=dict[str, str],
    responses={503: DATABASE_NOT_READY_RESPONSE},
)
def readiness(request: Request) -> dict[str, str] | JSONResponse:
    if not is_database_ready():
        return database_not_ready_response(request)
    return {"status": "ok"}


@router.get(
    "/health/storage",
    summary="Проверка доступности хранилища документов",
    responses={503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE},
)
def storage_health(
        storage: Annotated[S3ObjectStorage, Depends(get_registration_storage)],
) -> dict[str, str]:
    storage.check_bucket()
    return {"status": "ok"}
