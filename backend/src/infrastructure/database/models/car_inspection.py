from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class CarInspection(Base):
    __tablename__ = "car_inspections"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    car_id: Mapped[UUID] = mapped_column(ForeignKey("cars.id"), index=True)
    inspected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    mileage: Mapped[int]
    condition_description: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(String(24))
    act_file_url: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("mileage >= 0", name="ck_car_inspections_mileage"),
        CheckConstraint("result IN ('passed', 'needs_repair', 'unfit')", name="ck_car_inspections_result"),
    )
