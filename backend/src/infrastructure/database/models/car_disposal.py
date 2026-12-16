from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.database.models.base import Base


class CarDisposal(Base):
    __tablename__ = "car_disposals"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    car_id: Mapped[UUID] = mapped_column(ForeignKey("cars.id"), unique=True)
    disposal_type: Mapped[str] = mapped_column(String(24))
    decision_date: Mapped[date]
    reason: Mapped[str] = mapped_column(Text)
    document_url: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("disposal_type IN ('write_off', 'sale')", name="ck_car_disposals_type"),
    )
