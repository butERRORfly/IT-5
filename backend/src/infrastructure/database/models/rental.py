from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base
from backend.src.infrastructure.database.models.rental_status import RentalStatus


class Rental(Base):
    __tablename__ = "rentals"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    request_id: Mapped[UUID] = mapped_column(ForeignKey("rental_requests.id"), unique=True)
    client_id: Mapped[UUID] = mapped_column(ForeignKey("clients.id"), index=True)
    car_id: Mapped[UUID] = mapped_column(ForeignKey("cars.id"))
    pickup_location_id: Mapped[UUID] = mapped_column(ForeignKey("locations.id"))
    return_location_id: Mapped[UUID] = mapped_column(ForeignKey("locations.id"))
    actual_return_location_id: Mapped[UUID | None] = mapped_column(ForeignKey("locations.id"))
    contract_number: Mapped[str] = mapped_column(String(40), unique=True)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    daily_rate_at_booking: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(ForeignKey(RentalStatus.code))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_pickup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_return_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    contract_file_url: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("end_date > start_date", name="ck_rentals_period"),
        CheckConstraint("daily_rate_at_booking >= 0", name="ck_rentals_daily_rate"),
        CheckConstraint("total_cost >= 0", name="ck_rentals_total_cost"),
        CheckConstraint(
            "signed_at >= created_at "
            "AND actual_pickup_at >= COALESCE(signed_at, created_at) "
            "AND actual_return_at >= COALESCE(actual_pickup_at, signed_at, created_at) "
            "AND closed_at >= COALESCE(actual_return_at, actual_pickup_at, signed_at, created_at)",
            name="ck_rentals_event_order",
        ),
        Index(
            "ix_rentals_blocking_car_start",
            "car_id", "start_date",
            postgresql_where=text("status IN ('reserved', 'confirmed', 'active')"),
        ),
    )
