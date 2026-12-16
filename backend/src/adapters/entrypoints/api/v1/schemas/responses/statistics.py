from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from backend.src.domain.car import CarStatus
from backend.src.domain.payment import PaymentStatus
from backend.src.domain.rental import RentalStatus


class AvailableCarRow(BaseModel):
    car_id: UUID
    brand: str
    model: str
    daily_rate: Decimal
    current_location_id: UUID
    location: str


class RentalRegistryRow(BaseModel):
    rental_id: UUID
    client_id: UUID
    car_id: UUID
    contract_number: str
    status: RentalStatus
    brand: str
    model: str
    pickup_location: str
    return_location: str
    start_date: datetime
    end_date: datetime
    total_cost: Decimal
    paid_amount: Decimal | None
    paid_at: datetime | None


class LocationRevenueRow(BaseModel):
    pickup_location_id: UUID
    pickup_location: str
    payment_count: int
    revenue: Decimal


class LoyalClientRow(BaseModel):
    client_id: UUID
    completed_rentals: int


class RequestStatusCounts(BaseModel):
    total: int
    pending: int
    approved: int
    rejected: int
    cancelled: int


class UnpaidRentalRow(BaseModel):
    rental_id: UUID
    contract_number: str
    client_id: UUID
    car_id: UUID
    start_date: datetime
    total_cost: Decimal
    payment_id: UUID | None
    payment_status: PaymentStatus | None
    payment_created_at: datetime | None


class MonthlyRevenueRow(BaseModel):
    month: date
    payment_count: int
    revenue: Decimal
    change: Decimal
    cumulative_revenue: Decimal


class CarRankingRow(BaseModel):
    car_id: UUID
    brand: str
    model: str
    status: CarStatus
    rental_count: int
    revenue: Decimal
    utilization_percent: Decimal
    rental_rank: int
    revenue_rank: int
    utilization_rank: int
