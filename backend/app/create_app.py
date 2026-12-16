from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.concurrency import run_in_threadpool

from app.api.openapi import DESCRIPTION
from app.api.v1.router import router
from app.core.config import ROOT, Settings
from app.core.errors import conflict, invalid_input
from app.core.http import ApiMetadata
from app.db.session import DB, make_engine
from app.services.ranking import load_model


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await run_in_threadpool(config.media_dir.mkdir, parents=True, exist_ok=True)
        app.state.model = await run_in_threadpool(load_model, config.model_path)
        engine = make_engine(config.database_url)
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        app.state.redis = Redis.from_url(
            config.redis_url, decode_responses=True, socket_connect_timeout=1, socket_timeout=2
        )
        try:
            yield
        finally:
            await app.state.redis.aclose()
            await engine.dispose()

    app = FastAPI(
        title="HSE Marketplace",
        version="1.0",
        description=DESCRIPTION,
        swagger_ui_parameters={"filter": True, "displayRequestDuration": True},
        lifespan=lifespan,
    )
    app.add_middleware(ApiMetadata, prefix=router.prefix)
    app.include_router(router)
    app.mount("/media/demo", StaticFiles(directory=ROOT / "app" / "demo"), name="demo")
    app.mount(
        "/media/uploads",
        StaticFiles(directory=config.media_dir, check_dir=False),
        name="uploads",
    )
    app.state.settings = config
    app.add_exception_handler(RequestValidationError, invalid_input)
    app.add_exception_handler(IntegrityError, conflict)

    @app.get("/api/v1/health", tags=["Сервис"], summary="Проверить состояние API")
    async def health(db: DB) -> dict[str, str]:
        """Если API подключился к PostgreSQL, он вернёт `{"status":"ok"}`."""
        await db.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app
