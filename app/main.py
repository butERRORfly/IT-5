from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Сервис аренды автомобилей")

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    return app
