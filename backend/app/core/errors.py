"""Errors that may be returned without exposing provider internals."""


class AppError(Exception):
    """Carry a safe public error message and HTTP status."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def missing() -> AppError:
    """Hide resource existence from callers without access."""
    return AppError(404, "not_found", "Resource not found.")


def unavailable() -> AppError:
    """Report an upstream or persistence failure."""
    return AppError(503, "unavailable", "A required service is temporarily unavailable.")
