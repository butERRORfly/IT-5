from enum import StrEnum


class StatisticsReport(StrEnum):
    AVAILABLE_CARS = "available-cars"
    RENTALS = "rentals"
    LOCATION_REVENUE = "location-revenue"
    LOYAL_CLIENTS = "loyal-clients"
    REQUEST_STATUSES = "request-statuses"
    UNPAID_RENTALS = "unpaid-rentals"
    MONTHLY_REVENUE = "monthly-revenue"
    CAR_RANKING = "car-ranking"
