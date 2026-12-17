from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class Car(Base):
    __tablename__ = "cars"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    vin: Mapped[str] = mapped_column(String(17), unique=True)
    brand: Mapped[str] = mapped_column(String(60))
    model: Mapped[str] = mapped_column(String(80))
    license_plate: Mapped[str] = mapped_column(String(20), unique=True)
    daily_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(24))
    current_location_id: Mapped[UUID | None] = mapped_column(ForeignKey("locations.id"))
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('available', 'rented', 'maintenance', 'written_off', 'sold')",
            name="ck_cars_status",
        ),
        CheckConstraint("daily_rate >= 0", name="ck_cars_daily_rate"),
        Index("ix_cars_status_id", "status", "id"),
    )
