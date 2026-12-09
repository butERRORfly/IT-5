from fastapi import FastAPI
from backend.src.adapters.entrypoints.api.v1.routers import api_router
from backend.src.core.config import settings

app = FastAPI(
    title=settings.title,
)

app.include_router(api_router, prefix="/api/v1")
