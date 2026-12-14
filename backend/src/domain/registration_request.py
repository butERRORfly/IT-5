from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class RegistrationRequestStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class RegistrationDocumentType(StrEnum):
    PASSPORT = "passport"
    DRIVER_LICENSE = "driver_license"


@dataclass(frozen=True)
class RegistrationDocument:
    id: UUID
    document_type: RegistrationDocumentType
    file_url: str
    uploaded_at: datetime


@dataclass(frozen=True)
class RegistrationRequest:
    id: UUID
    user_id: UUID
    full_name: str = field(repr=False)
    passport_number: str = field(repr=False)
    driver_license: str = field(repr=False)
    phone: str = field(repr=False)
    submitted_at: datetime
    documents: tuple[RegistrationDocument, ...]
    status: RegistrationRequestStatus = RegistrationRequestStatus.PENDING
