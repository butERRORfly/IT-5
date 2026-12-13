from enum import StrEnum


class RentalStatus(StrEnum):
    DRAFT = "draft"
    RESERVED = "reserved"
    CONFIRMED = "confirmed"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
