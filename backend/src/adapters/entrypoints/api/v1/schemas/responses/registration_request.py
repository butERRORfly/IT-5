from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from backend.src.domain.registration_request import RegistrationRequestStatus


class RegistrationRequestSchema(BaseModel):
    id: UUID
    status: RegistrationRequestStatus
    submitted_at: datetime
