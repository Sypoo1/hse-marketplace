from pydantic import TypeAdapter, ValidationError
from redis.exceptions import RedisError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.cache import Cache
from app.models.views import ProductView

COUNTS = TypeAdapter(dict[int, int])
KEY = "popular"


async def from_database(db: AsyncSession) -> dict[int, int]:
    # На каждую пару пользователь–товар приходится только одна строка.
    rows = await db.execute(
        select(ProductView.product_id, func.count()).group_by(ProductView.product_id)
    )
    return {product_id: count for product_id, count in rows}


async def popularity(db: AsyncSession, cache: Cache) -> dict[int, int]:
    try:
        counts = await cache.client.get(cache.key(KEY))
        if counts is not None:
            return COUNTS.validate_json(counts)
    except (RedisError, ValidationError):
        pass
    return await from_database(db)
