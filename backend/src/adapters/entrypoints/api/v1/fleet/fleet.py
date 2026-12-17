from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.src.adapters.entrypoints.api.v1.auth.csrf import require_csrf
from backend.src.adapters.entrypoints.api.v1.dependencies import (
    get_admin_session,
    get_fleet_service,
    get_registration_storage,
    require_client,
)
from backend.src.adapters.entrypoints.api.v1.files.file_download import FILE_DOWNLOAD_RESPONSE, file_download_response
from backend.src.adapters.entrypoints.api.v1.schemas.requests.fleet import (
    CarCreateSchema,
    CarDisposalCreateSchema,
    CarInspectionCreateSchema,
    CarListQuery,
    CarUpdateSchema,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.error import (
    DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE,
    FLEET_AUTH_ERROR_RESPONSES,
    FLEET_CONFLICT_RESPONSE,
    FLEET_NOT_FOUND_RESPONSE,
    VALIDATION_ERROR_RESPONSE,
)
from backend.src.adapters.entrypoints.api.v1.schemas.responses.fleet import (
    AvailableCarSchema,
    CarDetailSchema,
    CarDisposalResponseSchema,
    CarInspectionResponseSchema,
    CarPageSchema,
    CarWithDocumentsSchema,
    LocationSchema,
)
from backend.src.application.services.fleet import CarDocumentUpload, FleetService
from backend.src.domain import fleet
from backend.src.domain.user import User

router = APIRouter(responses=FLEET_AUTH_ERROR_RESPONSES)
admin_router = APIRouter(
    prefix="/admin/cars",
    responses={**FLEET_AUTH_ERROR_RESPONSES, 422: VALIDATION_ERROR_RESPONSE},
)


@router.get(
    "/cars",
    summary="Список доступных автомобилей",
    response_model=list[AvailableCarSchema],
    dependencies=[Depends(require_client)],
)
def list_available_cars(
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> list[fleet.FleetCar]:
    return service.available_cars()


@router.get(
    "/locations",
    summary="Список пунктов выдачи и возврата",
    response_model=list[LocationSchema],
    dependencies=[Depends(require_client)],
)
def list_locations(
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> list[fleet.FleetLocation]:
    return service.locations()


@admin_router.get("", summary="Реестр автомобилей с фильтрами")
def list_admin_cars(
        query: Annotated[CarListQuery, Query()],
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarPageSchema:
    filters = fleet.FleetFilters(**query.model_dump())
    cars, total = service.list_cars(filters)
    return CarPageSchema.model_validate({
        "items": cars, "total": total, "page": filters.page, "page_size": filters.page_size,
    })


@admin_router.get("/{id}", summary="Карточка автомобиля", responses={404: FLEET_NOT_FOUND_RESPONSE})
def get_admin_car(
        id: UUID,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarDetailSchema:
    car, documents, inspection, disposal = service.get_card(id)
    return CarDetailSchema.model_validate({
        **asdict(car), "documents": documents, "last_inspection": inspection, "disposal": disposal,
    })


@admin_router.post(
    "", status_code=201,
    summary="Регистрация автомобиля в автопарке",
    responses={404: FLEET_NOT_FOUND_RESPONSE, 409: FLEET_CONFLICT_RESPONSE, 503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE},
)
def register_car(
        payload: CarCreateSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarWithDocumentsSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    car, documents = service.register(
        admin.id, payload.vin, payload.brand, payload.model, payload.license_plate,
        payload.daily_rate, payload.current_location_id,
        [CarDocumentUpload(**document.model_dump()) for document in payload.documents],
        get_registration_storage,
    )
    return CarWithDocumentsSchema.model_validate({**asdict(car), "documents": documents})


@admin_router.patch(
    "/{id}",
    summary="Обновление данных автомобиля",
    responses={404: FLEET_NOT_FOUND_RESPONSE, 409: FLEET_CONFLICT_RESPONSE},
)
def edit_car(
        id: UUID,
        payload: CarUpdateSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarWithDocumentsSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    car, documents = service.edit(admin.id, id, payload.model_dump(exclude_unset=True))
    return CarWithDocumentsSchema.model_validate({**asdict(car), "documents": documents})


@admin_router.post(
    "/{id}/inspections", status_code=201,
    summary="Регистрация осмотра автомобиля",
    responses={404: FLEET_NOT_FOUND_RESPONSE, 409: FLEET_CONFLICT_RESPONSE, 503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE},
)
def inspect_car(
        id: UUID,
        payload: CarInspectionCreateSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarInspectionResponseSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    inspection, status, affected = service.inspect(
        admin.id, id, payload.inspected_at, payload.mileage, payload.condition_description,
        payload.result, payload.act_upload_id, get_registration_storage,
    )
    return CarInspectionResponseSchema.model_validate({
        "id": inspection.id, "car_id": inspection.car_id, "inspected_at": inspection.inspected_at,
        "mileage": inspection.mileage, "condition_description": inspection.condition_description,
        "result": inspection.result, "has_act": inspection.has_act,
        "car_status": status, "affected_rental_ids": affected,
    })


@admin_router.post(
    "/{id}/disposal", status_code=201,
    summary="Оформление выбытия автомобиля",
    responses={404: FLEET_NOT_FOUND_RESPONSE, 409: FLEET_CONFLICT_RESPONSE, 503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE},
)
def dispose_car(
        id: UUID,
        payload: CarDisposalCreateSchema,
        request: Request,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> CarDisposalResponseSchema:
    admin, session_id = session
    require_csrf(request, session_id)
    disposal, status = service.dispose(
        admin.id, id, payload.disposal_type, payload.decision_date, payload.reason,
        payload.document_upload_id, get_registration_storage,
    )
    return CarDisposalResponseSchema(
        id=disposal.id, car_id=disposal.car_id, disposal_type=disposal.disposal_type,
        decision_date=disposal.decision_date, reason=disposal.reason, car_status=status,
    )


@admin_router.get(
    "/{id}/documents/{file_type}/{record_id}", response_class=Response,
    summary="Скачивание файла по автомобилю",
    responses={200: FILE_DOWNLOAD_RESPONSE, 404: FLEET_NOT_FOUND_RESPONSE, 503: DOCUMENT_STORAGE_UNAVAILABLE_RESPONSE},
)
def download_fleet_file(
        id: UUID,
        file_type: fleet.FleetFileType,
        record_id: UUID,
        session: Annotated[tuple[User, UUID], Depends(get_admin_session)],
        service: Annotated[FleetService, Depends(get_fleet_service)],
) -> Response:
    content = service.download(id, file_type, record_id, get_registration_storage)
    return file_download_response(f"{file_type.value}-{record_id}", content)
