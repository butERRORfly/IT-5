from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.src.domain.files import UploadPurpose


class UploadResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    upload_id: UUID
    purpose: UploadPurpose
    expires_at: datetime
