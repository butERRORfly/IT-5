from backend.src.application.exceptions.rental_request import RentalRequestError


class VinAlreadyExists(RentalRequestError):
    pass


class PlateAlreadyExists(RentalRequestError):
    pass


class CarAlreadyDisposed(RentalRequestError):
    pass


class CarHasObligations(RentalRequestError):
    pass


class InvalidCarState(RentalRequestError):
    pass


class InvalidCarDocuments(RentalRequestError):
    pass


class InvalidCarInspection(RentalRequestError):
    pass


class FleetFileNotFound(RentalRequestError):
    pass
