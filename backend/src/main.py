from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.bootstrap import Services, build_services
from src.config import Settings
from src.constants import APP_TITLE


def create_app(settings: Settings | None = None, *, services: Services | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = services if services is not None else build_services(settings or Settings.from_env())
        try:
            yield
        finally:
            if services is None:
                app.state.services.close()

    app = FastAPI(title=APP_TITLE, lifespan=lifespan)

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    return app
