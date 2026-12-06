"""Errors raised while building or sending an alert. The URL is not included."""


class NotifyError(Exception):
    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status
