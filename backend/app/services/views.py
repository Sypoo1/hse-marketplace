import logging
from datetime import timedelta

from redis.exceptions import RedisError
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.cache import Cache
from app.models.views import ProductView

VIEW_WINDOW = 60
log = logging.getLogger(__name__)


async def record_if_due(db: AsyncSession, user_id: int, product_id: int) -> bool:
    # После перезапуска Redis ключ может исчезнуть раньше, чем закончится окно.
    saved = await db.scalar(
        insert(ProductView)
        .values(user_id=user_id, product_id=product_id, visits=1)
        .on_conflict_do_update(
            index_elements=[ProductView.user_id, ProductView.product_id],
            set_={"visits": ProductView.visits + 1, "viewed_at": func.now()},
            where=ProductView.viewed_at <= func.now() - timedelta(seconds=VIEW_WINDOW),
        )
        .returning(ProductView.visits)
    )
    await db.commit()
    return saved is not None


async def record_view(db: AsyncSession, cache: Cache, user_id: int, product_id: int) -> None:
    key = cache.key(f"view:{user_id}:{product_id}")
    # Закрываем транзакцию чтения до обращения в Redis.
    await db.commit()
    try:
        if 0 <= await cache.client.ttl(key) <= VIEW_WINDOW:
            return
    except RedisError:
        log.warning("Таймер просмотров недоступен, проверяем время в PostgreSQL")
        await record_if_due(db, user_id, product_id)
        return
    if not await record_if_due(db, user_id, product_id):
        return
    try:
        await cache.client.set(key, "1", ex=VIEW_WINDOW)
    except RedisError:
        log.warning("Просмотр сохранён без таймера Redis")
