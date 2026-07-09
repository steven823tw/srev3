"""Custom exception hierarchy for the application.

All application-specific exceptions inherit from AppException.
Each exception carries an HTTP status code, error code, and message.
"""
from __future__ import annotations

from typing import Any


# Error code → runbook URL mapping
RUNBOOK_MAP: dict[str, str] = {
    "ASSET_NOT_FOUND": "/docs/runbooks/01_asset_not_found.md",
    "VALIDATION_ERROR": "/docs/runbooks/02_validation_error.md",
    "CONFLICT": "/docs/runbooks/03_conflict.md",
    "OPERATION_FAILED": "/docs/runbooks/04_operation_failed.md",
    "UNAUTHORIZED": "/docs/runbooks/05_unauthorized.md",
    "FORBIDDEN": "/docs/runbooks/06_forbidden.md",
}


class AppException(Exception):
    """Base application exception.

    Attributes:
        status_code: HTTP status code to return.
        error_code: Machine-readable error code (e.g. "ASSET_NOT_FOUND").
        message: Human-readable error message.
        details: Optional additional context.
        runbook_url: URL to runbook for this error code.
    """

    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details
        self.runbook_url = RUNBOOK_MAP.get(error_code)
        super().__init__(message)


class NotFoundException(AppException):
    """Resource not found (404)."""

    def __init__(self, resource: str, resource_id: str | int) -> None:
        super().__init__(
            status_code=404,
            error_code=f"{resource.upper()}_NOT_FOUND",
            message=f"{resource} with id '{resource_id}' not found",
        )


class ValidationException(AppException):
    """Request validation failed (422)."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            status_code=422,
            error_code="VALIDATION_ERROR",
            message=message,
            details=details,
        )


class ConflictException(AppException):
    """Resource conflict (409)."""

    def __init__(self, message: str) -> None:
        super().__init__(
            status_code=409,
            error_code="CONFLICT",
            message=message,
        )


class ForbiddenException(AppException):
    """Insufficient permissions (403)."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(
            status_code=403,
            error_code="FORBIDDEN",
            message=message,
        )


class UnauthorizedException(AppException):
    """Authentication required (401)."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=message,
        )


class OperationFailedException(AppException):
    """An operation failed during execution (500)."""

    def __init__(self, operation: str, reason: str) -> None:
        super().__init__(
            status_code=500,
            error_code="OPERATION_FAILED",
            message=f"Operation '{operation}' failed: {reason}",
        )
