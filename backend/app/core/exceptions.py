"""Domain exceptions mapped to HTTP codes in the API layer."""


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class InvalidDocumentError(AppError):
    def __init__(self, message: str):
        super().__init__(message, 422)


class ScannedPdfError(InvalidDocumentError):
    """PDF without extractable text: OCR is required (explicit message)."""


class DuplicateDocumentError(AppError):
    def __init__(self, message: str, existing_id: str = ""):
        super().__init__(message, 409)
        self.existing_id = existing_id


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, 404)


class ForbiddenError(AppError):
    def __init__(self, message: str = "Access forbidden"):
        super().__init__(message, 403)


class LLMUnavailableError(AppError):
    def __init__(self, message: str):
        super().__init__(message, 503)
