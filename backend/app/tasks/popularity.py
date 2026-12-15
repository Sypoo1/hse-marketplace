"""Единственная периодическая задача для небольшого каталога."""

import asyncio

from celery import Celery
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.session import make_engine
from app.services.popularity import COUNTS, KEY, from_database

settings = Settings()
celery_app = Celery("marketplace", broker=settings.redis_url)
celery_app.conf.update(
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "refresh-popularity": {
            "task": "marketplace.refresh_popularity",
            "schedule": 60.0,
            "options": {"expires": 55},
        }
    },
)


async def refresh(config: Settings) -> int:
    # Клиенты принадлежат циклу событий текущего запуска. Не разделяем пул между циклами.
    engine = make_engine(config.database_url)
    try:
        async with AsyncSession(engine) as db:
            counts = await from_database(db)
    finally:
        await engine.dispose()
    async with Redis.from_url(
        config.redis_url, socket_timeout=3, socket_connect_timeout=3
    ) as client:
        await client.set(f"{config.redis_prefix}:{KEY}", COUNTS.dump_json(counts), ex=180)
    return len(counts)


@celery_app.task(name="marketplace.refresh_popularity")
def refresh_popularity() -> int:
    return asyncio.run(refresh(settings))
