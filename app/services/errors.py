class ServiceError(Exception):
    """A business-rule problem, with a message that is safe to show the user."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code