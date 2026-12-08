from fastapi import APIRouter

from backend.src.adapters.entrypoints.api.v1.index import index

api_router = APIRouter()

api_router.include_router(index.router, tags=["Здоровье и готовность API"])
