from fastapi import APIRouter

from backend.src.adapters.entrypoints.api.v1.index import index
from backend.src.adapters.entrypoints.api.v1.health import health

api_router = APIRouter()

api_router.include_router(index.router, tags=["Домашняя страница"])
api_router.include_router(health.router, tags=["Здоровье и готовность API"])
