class RegistrationRequestError(Exception):
    pass


class RegistrationRequestPending(RegistrationRequestError):
    pass


class RegistrationAlreadyApproved(RegistrationRequestError):
    pass


class InvalidRegistrationDocumentSet(RegistrationRequestError):
    pass


class DuplicateRegistrationDocuments(RegistrationRequestError):
    pass


class InvalidRegistrationDocument(RegistrationRequestError):
    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field
