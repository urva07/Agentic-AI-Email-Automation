"""Errors raised when input validation fails."""

from .appError import AppError


class InputValidationError(AppError, ValueError):
    """Raised when an input value fails validation."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=400)
        self.name = self.__class__.__name__