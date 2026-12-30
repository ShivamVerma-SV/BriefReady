from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.routes import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import check_db_connection, get_db
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.schemas.common import HealthResponse


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="Clarity before code. Evidence-backed requirements clarification API.",
        version=settings.app_version,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )

    @app.middleware("http")
    async def security_and_size_middleware(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_body_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={
                            "error": {
                                "code": "payload_too_large",
                                "message": "Request payload is too large.",
                                "details": {},
                            }
                        },
                    )
            except ValueError:
                pass

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        safe_errors = []
        for err in exc.errors():
            # Never reflect raw submitted input (may contain API keys or sensitive text).
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            safe_errors.append({"field": loc or "request", "message": err.get("msg", "Invalid value")})
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "validation_error",
                    "message": safe_errors[0]["message"] if safe_errors else "Invalid request payload.",
                    "details": {"fields": safe_errors},
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "An unexpected server error occurred. Please try again.",
                    "details": {},
                }
            },
        )

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def root_health_check(
        db: Session = Depends(get_db),
        cfg: Settings = Depends(get_settings),
    ) -> HealthResponse:
        db_ok = check_db_connection(db)
        return HealthResponse(
            status="healthy" if db_ok else "degraded",
            service="briefready-api",
            version=cfg.app_version,
            database="connected" if db_ok else "unavailable",
            default_gemini_configured=cfg.default_gemini_configured,
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
