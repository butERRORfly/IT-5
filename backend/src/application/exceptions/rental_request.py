class RentalRequestError(Exception):
    pass


class ClientApprovalRequired(RentalRequestError):
    pass


class InvalidRentalPeriod(RentalRequestError):
    def __init__(self, field: str | None = None) -> None:
        self.field = field


class RentalRequestNotFound(RentalRequestError):
    pass


class CarNotFound(RentalRequestError):
    pass


class LocationNotFound(RentalRequestError):
    def __init__(self, field: str) -> None:
        self.field = field


class RentalAlreadyExists(RentalRequestError):
    pass


class RentalRequestCannotBeCancelled(RentalRequestError):
    pass


class RentalRequestNotApproved(RentalRequestError):
    pass


class InvalidRentalPrice(RentalRequestError):
    pass


class RentalNotFound(RentalRequestError):
    pass


class RentalContractUnavailable(RentalRequestError):
    pass


class InvalidRentalState(RentalRequestError):
    pass


class RentalAlreadySigned(RentalRequestError):
    pass


class ReservationConflict(RentalRequestError):
    pass
