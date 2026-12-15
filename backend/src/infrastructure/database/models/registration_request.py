from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, LargeBinary, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from backend.src.domain.registration_request import normalize_document_number
from backend.src.infrastructure.database.models.base import Base
from backend.src.infrastructure.database.models.registration_document import RegistrationDocument
from backend.src.infrastructure.database.types import EncryptedPassportNumber
from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher


class RegistrationRequest(Base):
    __tablename__ = "registration_requests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    full_name: Mapped[str] = mapped_column(String(200))
    passport_number: Mapped[str] = mapped_column(EncryptedPassportNumber())
    passport_number_fingerprint: Mapped[bytes] = mapped_column(LargeBinary(32))
    driver_license: Mapped[str] = mapped_column(String(30))
    phone: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(24), server_default="pending")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    documents: Mapped[list[RegistrationDocument]] = relationship()

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_registration_requests_status",
        ),
        Index(
            "uq_registration_requests_pending_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
        Index("ix_registration_requests_status_submitted", "status", "submitted_at", "id"),
        Index("ix_registration_requests_user_submitted", "user_id", "submitted_at", "id"),
        Index("ix_registration_requests_passport_fingerprint", "passport_number_fingerprint"),
        Index("ix_registration_requests_driver_license", "driver_license"),
    )

    @validates("passport_number", "driver_license")
    def _normalize_document_number(self, key: str, value: str) -> str:
        number = normalize_document_number(value)
        if key == "passport_number":
            self.passport_number_fingerprint = get_passport_cipher().fingerprint(number)
        return number
