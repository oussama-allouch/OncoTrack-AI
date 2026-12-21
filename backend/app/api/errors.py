class ApiError(Exception):
    """An operational error whose message is safe to return to the client."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)
