from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from uuid import uuid4

from src.modules.fleet.adapters.http.router import router as fleet_router
from src.modules.fleet.application.ports import FleetError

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
    app.include_router(fleet_router)

    @app.exception_handler(FleetError)
    async def fleet_error(request: Request, error: FleetError):
        correlation = request.headers.get("X-Request-ID") or uuid4().hex
        return JSONResponse(
            {"code": error.code, "message": str(error), "request_id": correlation},
            status_code=error.status, headers={"X-Request-ID": correlation},
        )

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    return app
