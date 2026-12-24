"""Domain exception hierarchy for Twiggy Genie shared services."""


class DomainError(Exception):
    """Base domain error with HTTP status code and machine-readable code."""

    status_code: int = 400
    error_code: str = "DOMAIN_ERROR"

    def __init__(self, message: str, *, error_code: str | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if error_code:
            self.error_code = error_code
        self.details = details or {}


class ValidationError(DomainError):
    status_code = 400
    error_code = "VALIDATION_ERROR"


class AuthenticationError(DomainError):
    status_code = 401
    error_code = "AUTHENTICATION_ERROR"


class ForbiddenError(DomainError):
    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(DomainError):
    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(DomainError):
    status_code = 409
    error_code = "CONFLICT"


class GuardrailError(DomainError):
    status_code = 422
    error_code = "GUARDRAIL_VIOLATION"
