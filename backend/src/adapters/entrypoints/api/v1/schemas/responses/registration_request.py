from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.src.domain.registration_request import RegistrationDocumentType, RegistrationRequestStatus


class RegistrationRequestSchema(BaseModel):
    id: UUID
    status: RegistrationRequestStatus
    submitted_at: datetime


class RegistrationRequestStateSchema(RegistrationRequestSchema):
    model_config = ConfigDict(from_attributes=True)

    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    rejection_reason: str | None


class RegistrationDocumentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: RegistrationDocumentType
    uploaded_at: datetime


class RegistrationRequestDetailSchema(RegistrationRequestStateSchema):
    user_id: UUID
    full_name: str
    passport_number: str
    driver_license: str
    phone: str
    documents: list[RegistrationDocumentSchema]


class RegistrationRequestPageSchema(BaseModel):
    items: list[RegistrationRequestStateSchema]
    page: int
    page_size: int
    total: int
