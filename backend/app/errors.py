from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Raised for any domain error. Serialized as { error: { code, message, meta? } }."""

    def __init__(self, status_code: int, code: str, message: str, meta: dict | None = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.meta = meta
        super().__init__(message)


def error_body(code: str, message: str, meta: dict | None = None) -> dict:
    body = {"error": {"code": code, "message": message}}
    if meta:
        body["error"]["meta"] = meta
    return body


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.code, exc.message, exc.meta),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=error_body(
                "VALIDATION_ERROR",
                "요청 형식이 올바르지 않습니다",
                {"details": exc.errors()},
            ),
        )
