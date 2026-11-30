"""FastAPI application entrypoint, middleware, error handlers, and /health."""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import content, db
from app.api.schemas import ErrorDetail, ErrorResponse, Health
from app.config import Settings, load_settings
<<<<<<< HEAD
from app.limits import BodySizeMiddleware

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
=======
from app.content import loader as content_loader
>>>>>>> main

logger = logging.getLogger("cardengine")


def _configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def error_response(
    status_code: int,
    code: str,
    message: str,
    reason: str | None = None,
) -> JSONResponse:
    """Build a JSONResponse matching Appendix A.3 error shape."""
    payload = ErrorResponse(
        error=ErrorDetail(code=code, message=message, reason=reason)
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(exclude_none=True),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    _configure_logging(settings.log_level)
    app.state.settings = settings
    app.state.topics = []

    # Load content — raises ValueError if any file is invalid (D10)
    try:
        content_loader.init_content(settings.content_dir)
    except ValueError as exc:
        # Fail hard at startup if content is invalid
        raise RuntimeError(f"Content validation failed: {exc}") from exc

    app.state.topics = list(content_loader.get_topics().keys())

    await db.open_pool(settings.database_url)
    logger.info(
        "Backend started (topics=%s, gemini_configured=%s)",
        app.state.topics,
        bool(settings.gemini_api_key),
    )
    try:
        yield
    finally:
        await db.close_pool()
        logger.info("Backend stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is not None:
        cors_origins = list(settings.cors_origins)
    else:
        raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
        cors_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

    application = FastAPI(
        title="Kids Creativity Card Engine",
        version="0.1.0",
        lifespan=lifespan,
    )
    if settings is not None:
        application.state.settings = settings
        application.state.topics = []

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Body size cap (Phase 4) — applied after CORS so CORS preflight isn't capped
    max_drawing_bytes = int(os.getenv("MAX_DRAWING_BYTES", "300000"))
    application.add_middleware(BodySizeMiddleware, max_bytes=max_drawing_bytes)

    # Wire up the sessions router
    from app.api.sessions import router as sessions_router  # noqa: PLC0415
    application.include_router(sessions_router)

    @application.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        # Never log request or response bodies.
        logger.info(
            "%s %s %d %.2fms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    @application.exception_handler(db.DatabaseUnavailableError)
    async def db_unavailable_handler(
        request: Request, exc: db.DatabaseUnavailableError
    ):
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "db_unavailable",
            "Database is currently unavailable.",
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ):
        return error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "invalid_request",
            "Request validation failed.",
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ):
        return error_response(
            exc.status_code,
            "http_error",
            str(exc.detail) if exc.detail else "Request failed.",
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            "An internal error occurred.",
        )

    # Include API router (sessions, card, answer, clue, summary)
    from app.api.router import router as _api_router  # noqa: PLC0415
    application.include_router(_api_router)

    @application.get("/health", response_model=Health)
    async def health(request: Request):
        app_settings: Settings = request.app.state.settings
        topics: list[str] = getattr(request.app.state, "topics", [])
        gemini_configured = bool(app_settings.gemini_api_key)

        db_ok = await db.check_db()
        if not db_ok:
            degraded = Health(
                status="degraded",
                db="unavailable",
                topics=topics,
                gemini_configured=gemini_configured,
            )
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content=degraded.model_dump(),
            )

        return Health(
            status="ok",
            db="ok",
            topics=topics,
            gemini_configured=gemini_configured,
        )

    return application


app = create_app()
