from backend.src.application.exceptions.rental_request import RentalRequestError


class PickupAlreadyRecorded(RentalRequestError):
    pass


class PickupIdentityNotVerified(RentalRequestError):
    field = "identity_verified"


class PickupInspectionFailed(RentalRequestError):
    field = "result"


class PickupLocationMismatch(RentalRequestError):
    pass


class RentalPaymentNotConfirmed(RentalRequestError):
    pass


class InvalidRentalEventTime(RentalRequestError):
    field = "occurred_at"


class InspectionDocumentNotFound(RentalRequestError):
    pass
