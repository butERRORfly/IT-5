from fastapi import APIRouter
from backend.src.adapters.entrypoints.api.v1 import rentals
from backend.src.adapters.entrypoints.api.v1.registration_requests import registration_requests
from backend.src.adapters.entrypoints.api.v1.rental_requests import rental_requests

from backend.src.adapters.entrypoints.api.v1.index import index
from backend.src.adapters.entrypoints.api.v1.health import health
from backend.src.adapters.entrypoints.api.v1.auth import auth_pages, login, logout, register

api_router = APIRouter()

# API.
api_router.include_router(index.router, tags=["Домашняя страница"])
api_router.include_router(health.router, tags=["Здоровье и готовность API"])
api_router.include_router(register.router, tags=["Регистрация"])
api_router.include_router(login.router, tags=["Авторизация"])
api_router.include_router(logout.router, tags=["Авторизация"])
api_router.include_router(registration_requests.router, tags=["Анкеты на регистрацию клиента"])
api_router.include_router(rental_requests.router, tags=["Заявки на аренду"])

api_router.include_router(rentals.router, tags=["Договоры аренды"])

# Pages.
api_router.include_router(auth_pages.router)
