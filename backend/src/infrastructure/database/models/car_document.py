from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class CarDocument(Base):
    __tablename__ = "car_documents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    car_id: Mapped[UUID] = mapped_column(ForeignKey("cars.id"), index=True)
    document_type: Mapped[str] = mapped_column(String(40))
    document_number: Mapped[str | None] = mapped_column(String(60))
    file_url: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("document_type IN ('sts', 'pts', 'insurance')", name="ck_car_documents_type"),
    )
