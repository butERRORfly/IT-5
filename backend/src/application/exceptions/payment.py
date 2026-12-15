from backend.src.application.exceptions.rental_request import RentalRequestError


class PaymentNotFound(RentalRequestError):
    pass


class PaymentPending(RentalRequestError):
    pass


class PaymentAlreadyConfirmed(RentalRequestError):
    pass


class PaymentReceiptConflict(RentalRequestError):
    pass


class PaymentProviderUnavailable(Exception):
    pass


class ExternalPaymentAlreadyUsed(Exception):
    pass
