"""API errors with a machine-readable code (DESIGN §4.8)."""
from fastapi import HTTPException


class ApiError(HTTPException):
    def __init__(self, status_code: int, code: str, message: str, detail=None):
        super().__init__(status_code=status_code, detail=message)
        self.code = code
        self.extra = detail


def not_found(message="Data tidak ditemukan"):
    return ApiError(404, "NOT_FOUND", message)


def forbidden(message="Anda tidak punya akses"):
    return ApiError(403, "FORBIDDEN", message)


def validation(message, detail=None):
    return ApiError(400, "VALIDATION_ERROR", message, detail)
