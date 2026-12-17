from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.src.domain.car import CarStatus
from backend.src.domain.fleet import CarDisposalType, CarDocumentType, CarInspectionResult


class AvailableCarSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    brand: str
    model: str
    daily_rate: Decimal
    status: CarStatus
    current_location_id: UUID | None


class LocationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    address: str


class CarSchema(AvailableCarSchema):
    vin: str
    license_plate: str
    registered_at: datetime


class CarDocumentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: CarDocumentType
    document_number: str | None
    uploaded_at: datetime


class CarInspectionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    car_id: UUID
    inspected_at: datetime
    mileage: int
    condition_description: str
    result: CarInspectionResult
    has_act: bool


class CarDisposalSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    car_id: UUID
    disposal_type: CarDisposalType
    decision_date: date
    reason: str


class CarWithDocumentsSchema(CarSchema):
    documents: list[CarDocumentSchema]


class CarDetailSchema(CarWithDocumentsSchema):
    last_inspection: CarInspectionSchema | None
    disposal: CarDisposalSchema | None


class CarInspectionResponseSchema(CarInspectionSchema):
    car_status: CarStatus
    affected_rental_ids: list[UUID]


class CarDisposalResponseSchema(CarDisposalSchema):
    car_status: CarStatus


class CarPageSchema(BaseModel):
    items: list[CarSchema]
    page: int
    page_size: int
    total: int
