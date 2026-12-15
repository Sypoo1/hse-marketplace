from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import asyncpg
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.create_app import create_app
from app.db.session import make_engine
from tests.database import migrate

pytest_plugins = ("tests.accounts", "tests.checkout", "tests.api_report")

TEST_SERVER = "market:localtest@127.0.0.1:55439"


@pytest.fixture
def model_path(tmp_path: Path) -> Path:
    return tmp_path / "absent.cbm"


@pytest.fixture
async def settings(tmp_path: Path, model_path: Path) -> AsyncIterator[Settings]:
    # Каждый тест владеет отдельной БД. Даже параллельные покупки реально фиксируются.
    name = "test_" + uuid4().hex
    admin = await asyncpg.connect(f"postgresql://{TEST_SERVER}/market_test")
    await admin.execute(f'CREATE DATABASE "{name}"')
    try:
        config = Settings(
            database_url=f"postgresql+asyncpg://{TEST_SERVER}/{name}",
            redis_url="redis://127.0.0.1:56379/0",
            redis_prefix=name,
            media_dir=tmp_path / "uploads",
            model_path=model_path,
            demo=False,
        )
        engine = make_engine(config.database_url)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(migrate)
        finally:
            await engine.dispose()
        yield config
    finally:
        await admin.execute(f'DROP DATABASE "{name}"')
        await admin.close()


@pytest.fixture
async def app(settings: Settings) -> AsyncIterator[FastAPI]:
    application = create_app(settings)
    async with application.router.lifespan_context(application):
        yield application


@pytest.fixture
async def client(app: FastAPI, http_hooks) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app), event_hooks=http_hooks, base_url="http://test/api/v1/"
    ) as api:
        yield api
