from fastapi import APIRouter
from backend.src.adapters.entrypoints.api.v1 import rental_requests

from backend.src.adapters.entrypoints.api.v1.index import index
from backend.src.adapters.entrypoints.api.v1.health import health
from backend.src.adapters.entrypoints.api.v1.auth import login, auth_pages, register

api_router = APIRouter()

api_router.include_router(index.router, tags=["Домашняя страница"])
api_router.include_router(health.router, tags=["Здоровье и готовность API"])
api_router.include_router(register.router, tags=["Регистрация"])
api_router.include_router(login.router, tags=["Авторизация"])
api_router.include_router(auth_pages.router)
api_router.include_router(rental_requests.router)
