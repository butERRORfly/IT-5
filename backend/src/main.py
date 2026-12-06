from fastapi import FastAPI

from src.constants import APP_TITLE


def create_app() -> FastAPI:
    app = FastAPI(title=APP_TITLE)

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    return app
