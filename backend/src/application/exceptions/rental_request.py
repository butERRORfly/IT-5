class RentalRequestError(Exception):
    pass


class ClientApprovalRequired(RentalRequestError):
    pass


class InvalidRentalPeriod(RentalRequestError):
    pass


class RentalRequestNotFound(RentalRequestError):
    pass


class CarNotFound(RentalRequestError):
    pass


class LocationNotFound(RentalRequestError):
    def __init__(self, field: str) -> None:
        self.field = field


class RentalAlreadyExists(RentalRequestError):
    pass
