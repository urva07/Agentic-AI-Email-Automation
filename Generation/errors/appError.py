"""Base exception for application errors."""


class AppError(Exception):
    """An application error with a message and HTTP status code."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code