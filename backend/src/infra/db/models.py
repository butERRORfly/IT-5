"""Persistence mappings for the fleet. Alembic owns the physical schema."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Identity, Numeric, String, Table, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class IdentityRow:
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)


class Location(IdentityRow, Base):
    __tablename__ = "locations"
    name: Mapped[str] = mapped_column(String(120))
    address: Mapped[str]


class Car(IdentityRow, Base):
    __tablename__ = "cars"
    vin: Mapped[str] = mapped_column(String(17), unique=True)
    brand: Mapped[str] = mapped_column(String(60))
    model: Mapped[str] = mapped_column(String(80))
    license_plate: Mapped[str] = mapped_column(String(20), unique=True)
    daily_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(24))
    current_location_id: Mapped[int | None] = mapped_column(ForeignKey("locations.id"))
    registered_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CarDocument(IdentityRow, Base):
    __tablename__ = "car_documents"
    car_id: Mapped[int] = mapped_column(ForeignKey("cars.id"))
    document_type: Mapped[str] = mapped_column(String(40))
    document_number: Mapped[str | None] = mapped_column(String(60))
    file_url: Mapped[str]
    uploaded_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CarDisposal(IdentityRow, Base):
    __tablename__ = "car_disposals"
    car_id: Mapped[int] = mapped_column(ForeignKey("cars.id"), unique=True)
    disposal_type: Mapped[str] = mapped_column(String(24))
    decision_date: Mapped[date]
    reason: Mapped[str]
    document_url: Mapped[str]


class InspectionFields:
    inspected_at: Mapped[datetime]
    mileage: Mapped[int]
    condition_description: Mapped[str]
    result: Mapped[str] = mapped_column(String(24))
    act_file_url: Mapped[str | None]


class CarInspection(InspectionFields, IdentityRow, Base):
    __tablename__ = "car_inspections"
    car_id: Mapped[int] = mapped_column(ForeignKey("cars.id"))


# Only the shared columns needed by rental operations. The rentals module owns DDL.
rental_rows = Table(
    "rentals", Base.metadata,
    Column("id", BigInteger, primary_key=True),
    Column("car_id", BigInteger, nullable=False),
    Column("pickup_location_id", BigInteger, nullable=False),
    Column("status", String(24), nullable=False),
    Column("actual_return_at", DateTime(timezone=True)),
)


class Inspection(InspectionFields, IdentityRow, Base):
    __tablename__ = "inspections"
    rental_id: Mapped[int] = mapped_column(ForeignKey("rentals.id"))
    inspection_type: Mapped[str] = mapped_column(String(24))


class InspectionPhoto(IdentityRow, Base):
    __tablename__ = "inspection_photos"
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id"))
    file_url: Mapped[str]
    uploaded_at: Mapped[datetime] = mapped_column(server_default=func.now())
