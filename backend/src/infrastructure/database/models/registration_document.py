from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class RegistrationDocument(Base):
    __tablename__ = "registration_documents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    registration_request_id: Mapped[UUID] = mapped_column(ForeignKey("registration_requests.id"))
    document_type: Mapped[str] = mapped_column(String(40))
    file_url: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "document_type IN ('passport', 'driver_license')",
            name="ck_registration_documents_type",
        ),
        UniqueConstraint(
            "registration_request_id", "document_type", name="uq_registration_documents_request_type"
        ),
    )
