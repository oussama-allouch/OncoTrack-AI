from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api.analysis import router as analysis_router
from app.api.auth import LoginThrottle, router as auth_router
from app.api.clinical import router as clinical_router
from app.api.errors import ApiError
from app.api.health import router as health_router
from app.api.limits import ApiLimits
from app.api.reports import router as reports_router

app = FastAPI(
    title="OncoTrack AI",
    description="API for the OncoTrack AI academic research prototype.",
    version="0.1.0",
)
app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(clinical_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.state.login_throttle = LoginThrottle()
app.add_middleware(ApiLimits)


@app.exception_handler(RequestValidationError)
async def invalid_request(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    # Never reflect rejected document text, passwords or token values.
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid request",
            "errors": [{"type": item["type"]} for item in error.errors()],
        },
    )


@app.exception_handler(ApiError)
async def operational_error(request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse(status_code=error.status_code, content={"detail": error.detail})


@app.exception_handler(IntegrityError)
async def conflict(request: Request, error: IntegrityError) -> JSONResponse:
    return JSONResponse(
        status_code=409, content={"detail": "Resource conflicts with existing data"}
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(
        status_code=503, content={"detail": "Database operation unavailable"}
    )
