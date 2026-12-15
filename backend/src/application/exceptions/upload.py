class UploadError(Exception):
    pass


class UploadNotFound(UploadError):
    pass


class UploadPurposeMismatch(UploadError):
    pass


class UploadPurposeForbidden(UploadError):
    pass


class InvalidUploadFile(UploadError):
    pass
