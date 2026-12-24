"""DRF exception handler mapping DomainError to structured HTTP responses."""

from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.exceptions.errors import DomainError


def custom_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return Response(
            {
                "error": exc.message,
                "code": exc.error_code,
                "details": exc.details,
            },
            status=exc.status_code,
        )
    return exception_handler(exc, context)
