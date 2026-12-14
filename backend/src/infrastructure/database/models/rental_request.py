from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class RentalRequest(Base):
    __tablename__ = "rental_requests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    client_id: Mapped[UUID] = mapped_column(ForeignKey("clients.id"), index=True)
    car_id: Mapped[UUID] = mapped_column(ForeignKey("cars.id"))
    pickup_location_id: Mapped[UUID] = mapped_column(ForeignKey("locations.id"))
    return_location_id: Mapped[UUID] = mapped_column(ForeignKey("locations.id"))
    requested_start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    requested_end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24), server_default="pending")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "requested_end_at > requested_start_at", name="ck_rental_requests_period"
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled')",
            name="ck_rental_requests_status",
        ),
    )
