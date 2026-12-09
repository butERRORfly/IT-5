from pathlib import Path
from fastapi import FastAPI
from backend.src.adapters.entrypoints.api.v1.routers import api_router
from backend.src.core.config import settings
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title=settings.title,
)

BASE_DIR = Path(__file__).resolve().parent.parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(api_router, prefix="/api/v1")
