from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    rental_id: Mapped[UUID] = mapped_column(ForeignKey("rentals.id"))
    inspection_type: Mapped[str] = mapped_column(String(24))
    inspected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    mileage: Mapped[int]
    condition_description: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(String(24))
    act_file_url: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("inspection_type IN ('pickup', 'return')", name="ck_inspections_type"),
        CheckConstraint("mileage >= 0", name="ck_inspections_mileage"),
        CheckConstraint("result IN ('passed', 'needs_repair', 'unfit')", name="ck_inspections_result"),
        Index("ix_inspections_rental_type", "rental_id", "inspection_type"),
    )
