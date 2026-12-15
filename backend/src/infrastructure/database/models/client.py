from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, LargeBinary, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, validates

from backend.src.domain.registration_request import normalize_document_number
from backend.src.infrastructure.database.models.base import Base
from backend.src.infrastructure.database.types import EncryptedPassportNumber
from backend.src.infrastructure.utils.passport_encryption import get_passport_cipher


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    registration_request_id: Mapped[UUID] = mapped_column(
        ForeignKey("registration_requests.id"), unique=True
    )
    full_name: Mapped[str] = mapped_column(String(200))
    passport_number: Mapped[str] = mapped_column(EncryptedPassportNumber())
    passport_number_fingerprint: Mapped[bytes] = mapped_column(LargeBinary(32))
    driver_license: Mapped[str] = mapped_column(String(30), unique=True)
    phone: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("passport_number_fingerprint", name="uq_clients_passport_number_fingerprint"),
    )

    @validates("passport_number", "driver_license")
    def _normalize_document_number(self, key: str, value: str) -> str:
        number = normalize_document_number(value)
        if key == "passport_number":
            self.passport_number_fingerprint = get_passport_cipher().fingerprint(number)
        return number
