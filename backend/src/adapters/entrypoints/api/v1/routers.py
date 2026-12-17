from fastapi import APIRouter
from backend.src.adapters.entrypoints.api.v1.statistics import statistics
from backend.src.adapters.entrypoints.api.v1.fleet import fleet
from backend.src.adapters.entrypoints.api.v1.payments import payments
from backend.src.adapters.entrypoints.api.v1.files import uploads
from backend.src.adapters.entrypoints.api.v1.registration_requests import (
    admin,
    admin_pages,
    owner_pages,
    registration_requests,
)
from backend.src.adapters.entrypoints.api.v1.rental_requests import rental_requests

from backend.src.adapters.entrypoints.api.v1.index import index
from backend.src.adapters.entrypoints.api.v1.health import health
from backend.src.adapters.entrypoints.api.v1.auth import auth_pages, login, logout, me, register
from backend.src.adapters.entrypoints.api.v1.rentals import admin_rentals, inspection_documents, rentals

api_router = APIRouter()

# API.
api_router.include_router(index.router, tags=["Домашняя страница"])
api_router.include_router(health.router, tags=["Здоровье и готовность API"])
api_router.include_router(register.router, tags=["Регистрация"])
api_router.include_router(login.router, tags=["Авторизация"])
api_router.include_router(logout.router, tags=["Авторизация"])
api_router.include_router(me.router, tags=["Авторизация"])
api_router.include_router(uploads.router, tags=["Загрузка документов"])
api_router.include_router(registration_requests.router, tags=["Анкеты на регистрацию клиента"])
api_router.include_router(admin.router, tags=["Рассмотрение анкет"])
api_router.include_router(rental_requests.router, tags=["Заявки на аренду"])
api_router.include_router(rentals.router, tags=["Договоры аренды"])
api_router.include_router(admin_rentals.router, tags=["Исполнение договоров аренды"])
api_router.include_router(inspection_documents.router, tags=["Документы договорных осмотров"])
api_router.include_router(payments.router, tags=["Оплата аренды"])

api_router.include_router(fleet.router, tags=["Автопарк"])
api_router.include_router(fleet.admin_router, tags=["Управление автопарком"])
api_router.include_router(statistics.router, tags=["Статистика"])

# Pages.
api_router.include_router(auth_pages.router)
api_router.include_router(admin_pages.router)
api_router.include_router(owner_pages.router)
