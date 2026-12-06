from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from src.modules.fleet.application.ports import FleetError
from src.modules.fleet.application.service import FleetService
from src.shared.adapters.http.actor import Actor, get_actor

router = APIRouter(prefix="/api/v1", tags=["Автопарк"])
Id = Annotated[int, Field(gt=0)]
Brand = Annotated[str, StringConstraints(min_length=1, max_length=60)]
Model = Annotated[str, StringConstraints(min_length=1, max_length=80)]
def uppercase_plate(value):
    return value.upper() if isinstance(value, str) else value


Plate = Annotated[str, StringConstraints(min_length=1, max_length=20), BeforeValidator(uppercase_plate)]
Rate = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Upload = Annotated[str, StringConstraints(min_length=1, max_length=256)]
DocType = Literal["sts", "pts", "insurance"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Document(Input):
    document_type: DocType
    document_number: Annotated[str, Field(max_length=60)] | None = None
    upload_id: Upload


class CarIn(Input):
    vin: Annotated[str, StringConstraints(pattern=r"^[a-hj-npr-zA-HJ-NPR-Z0-9]{17}$"), AfterValidator(str.upper)]
    brand: Brand
    model: Model
    license_plate: Plate
    daily_rate: Rate
    current_location_id: Id
    documents: list[Document] = Field(min_length=3, max_length=3)


class CarPatch(Input):
    brand: Brand | None = None
    model: Model | None = None
    license_plate: Plate | None = None
    daily_rate: Rate | None = None
    current_location_id: Id | None = None


class Inspection(Input):
    inspected_at: AwareDatetime
    mileage: int = Field(ge=0, le=2147483647)
    condition_description: str = Field(min_length=1)
    result: Literal["passed", "needs_repair", "unfit"]
    act_upload_id: Upload | None = None


class Disposal(Input):
    disposal_type: Literal["write_off", "sale"]
    decision_date: date
    reason: str = Field(min_length=1)
    document_upload_id: Upload


def admin(actor: Annotated[Actor, Depends(get_actor)]) -> Actor:
    if "admin" not in actor.roles:
        raise FleetError(403, "FORBIDDEN", "Требуется роль администратора")
    return actor


def service(request: Request) -> FleetService:
    services = request.app.state.services
    if services.uow is None:
        raise FleetError(503, "DATABASE_UNAVAILABLE", "Подключение к PostgreSQL не настроено")
    return FleetService(services.uow, services.files)


Admin = Annotated[Actor, Depends(admin)]
Fleet = Annotated[FleetService, Depends(service)]


@router.get("/locations")
def locations(actor: Annotated[Actor, Depends(get_actor)], fleet: Fleet):
    if "admin" not in actor.roles and ("client" not in actor.roles or actor.client_id is None):
        raise FleetError(403, "FORBIDDEN", "Требуется доступ к автопарку")
    with fleet.uow.fleet(actor.user_id) as repo:
        return repo.locations()


@router.post("/uploads", status_code=201)
def upload(actor: Admin, request: Request, file: Annotated[UploadFile, File()],
           purpose: Annotated[Literal["sts", "pts", "insurance", "disposal", "car_act"], Form()]):
    limit = 10 * 1024 * 1024
    content = file.file.read(limit + 1)
    if not content or len(content) > limit:
        raise FleetError(422, "INVALID_ATTACHMENT", "Допустимый размер файла от 1 байта до 10 МиБ")
    try:
        identity = request.app.state.services.files.register_upload(content, owner_id=actor.user_id, purpose=purpose)
    except OSError as error:
        raise FleetError(503, "STORAGE_UNAVAILABLE", "Не удалось сохранить файл") from error
    return {"upload_id": identity, "purpose": purpose}


def public_car(row):
    return row | {"daily_rate": format(row["daily_rate"], ".2f")}


@router.post("/admin/cars", status_code=201)
def create_car(body: CarIn, actor: Admin, fleet: Fleet):
    fields = body.model_dump()
    documents = fields.pop("documents")
    return public_car(fleet.register(actor.user_id, fields, documents))


@router.get("/admin/cars/{car_id}")
def car_detail(car_id: Id, actor: Admin, fleet: Fleet):
    with fleet.uow.fleet(actor.user_id) as repo:
        return public_car(repo.car(car_id) | repo.history(car_id))


@router.patch("/admin/cars/{car_id}")
def patch_car(car_id: Id, body: CarPatch, actor: Admin, fleet: Fleet):
    fields = body.model_dump(exclude_unset=True)
    if any(value is None for value in fields.values()):
        raise FleetError(422, "INVALID_FIELD", "Укажите значение изменяемого поля")
    return public_car(fleet.patch(actor.user_id, car_id, fields))


@router.post("/admin/cars/{car_id}/inspections", status_code=201)
def inspect_car(car_id: Id, body: Inspection, actor: Admin, fleet: Fleet):
    return fleet.inspect(actor.user_id, car_id, body.model_dump(exclude={"act_upload_id"}), body.act_upload_id)


@router.post("/admin/cars/{car_id}/disposal", status_code=201)
def dispose_car(car_id: Id, body: Disposal, actor: Admin, fleet: Fleet):
    return fleet.dispose(actor.user_id, car_id, body.model_dump(exclude={"document_upload_id"}), body.document_upload_id)


@router.get("/admin/cars/{car_id}/{kind}/{record_id}/file")
def download(car_id: Id, kind: Literal["documents", "inspections", "disposals"], record_id: Id, actor: Admin, fleet: Fleet):
    with fleet.uow.fleet(actor.user_id) as repo:
        key = repo.file_key(car_id, kind, record_id)
    try:
        handle = fleet.files.open(key)
    except OSError as error:
        raise FleetError(503, "STORAGE_UNAVAILABLE", "Не удалось открыть документ") from error

    def chunks():
        with handle:
            while chunk := handle.read(65536):
                yield chunk

    return StreamingResponse(chunks(), media_type="application/octet-stream", headers={"Content-Disposition": "attachment"})
