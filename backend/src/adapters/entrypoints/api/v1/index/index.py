from fastapi import APIRouter

router = APIRouter()


@router.get("/healthiness")
def healthiness():
    return {"status": "ok"}
