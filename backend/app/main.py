from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from structlog import get_logger

from app.api.dev import router as dev_router
from app.api.v1.router import router as api_router
from app.api.webhooks.router import router as webhooks_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import create_db_engine, create_db_sessionmaker

configure_logging(settings.log_level, json_logs=not settings.debug)
log = get_logger()

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_db_engine()
    app.state.engine = engine
    app.state.sessionmaker = create_db_sessionmaker(engine)
    log.info("app_started", env=settings.app_env)

    try:
        yield
    finally:
        await engine.dispose()
        log.info("app_stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(api_router)
    app.include_router(webhooks_router)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/healthz", tags=["ops"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["ops"])
    async def readyz(request: Request) -> JSONResponse:
        try:
            async with request.app.state.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse({"status": "unavailable"}, status_code=503)

        return JSONResponse({"status": "ok"})

    if settings.debug:
        app.include_router(dev_router)

    return app


app = create_app()
