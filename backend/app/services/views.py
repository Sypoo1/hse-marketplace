from redis.exceptions import RedisError
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.cache import Cache
from app.models.views import ProductView

VIEW_WINDOW = 60


async def record_view(db: AsyncSession, cache: Cache, user_id: int, product_id: int) -> None:
    key = cache.key(f"view:{user_id}:{product_id}")
    # Закрываем транзакцию чтения до обращения в Redis.
    await db.commit()
    try:
        if not await cache.client.set(key, "1", nx=True, ex=VIEW_WINDOW):
            return
    except RedisError:
        # При недоступности таймера сохраняем историю, даже если счётчик вырастет.
        pass
    await db.execute(
        insert(ProductView)
        .values(user_id=user_id, product_id=product_id, visits=1)
        .on_conflict_do_update(
            index_elements=[ProductView.user_id, ProductView.product_id],
            set_={"visits": ProductView.visits + 1, "viewed_at": func.now()},
        )
    )
    await db.commit()
