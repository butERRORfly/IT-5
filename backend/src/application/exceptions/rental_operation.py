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


class ReturnAlreadyRecorded(RentalRequestError):
    pass


class ReturnPickupNotRecorded(RentalRequestError):
    pass


class InvalidReturnEventTime(RentalRequestError):
    field = "occurred_at"


class ReturnMileageBelowPickup(RentalRequestError):
    field = "mileage"


class InspectionDocumentNotFound(RentalRequestError):
    pass


class RentalReturnNotRecorded(RentalRequestError):
    pass


class RentalDiscrepanciesUnresolved(RentalRequestError):
    field = "discrepancies_resolved"


class RentalResolutionNoteRequired(RentalRequestError):
    field = "resolution_note"


class RentalReceiptNotFound(RentalRequestError):
    pass
