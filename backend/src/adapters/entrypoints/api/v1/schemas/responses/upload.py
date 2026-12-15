from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.src.domain.registration_request import RegistrationDocumentType


class UploadResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    upload_id: UUID
    purpose: RegistrationDocumentType
    expires_at: datetime
