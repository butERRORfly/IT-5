class UploadError(Exception):
    pass


class UploadNotFound(UploadError):
    pass


class UploadPurposeMismatch(UploadError):
    pass
