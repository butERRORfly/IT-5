from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.infrastructure.constants.constants import MAX_PRICE
from backend.src.infrastructure.database.models.base import Base


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    rental_id: Mapped[UUID] = mapped_column(ForeignKey("rentals.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    payment_method: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(24))
    external_transaction_id: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    receipt_file_url: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(f"amount >= 0 AND amount <= {MAX_PRICE}", name="ck_payments_amount"),
        CheckConstraint("status IN ('pending', 'confirmed', 'failed')", name="ck_payments_status"),
        CheckConstraint(
            "status != 'confirmed' OR (external_transaction_id IS NOT NULL AND confirmed_at IS NOT NULL)",
            name="ck_payments_confirmed_fields",
        ),
        UniqueConstraint("external_transaction_id", name="uq_payments_external_transaction_id"),
        Index("ix_payments_rental_history", "rental_id", "created_at", "id"),
        Index(
            "ix_payments_confirmed_at", "confirmed_at",
            postgresql_include=["rental_id", "amount"],
            postgresql_where=text("status = 'confirmed'"),
        ),
        Index("uq_payments_rental_pending", "rental_id", unique=True, postgresql_where=text("status = 'pending'")),
        Index(
            "uq_payments_rental_confirmed", "rental_id",
            unique=True, postgresql_where=text("status = 'confirmed'"),
        ),
    )
