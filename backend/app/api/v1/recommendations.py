from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies.auth import Viewer
from app.api.dependencies.cache import Store
from app.db.session import DB
from app.models.catalog import Product
from app.schemas.catalog import ProductOut
from app.services.popularity import popularity
from app.services.recommendations import ranked_products

router = APIRouter(tags=["Рекомендации"])


async def feed(viewer: Viewer, cache: Store, db: DB, request: Request) -> list[Product]:
    user_id = viewer.user.id if viewer else None
    # Закрываем транзакцию чтения сессии пользователя до обращения в Redis.
    await db.commit()
    counts = await popularity(db, cache)
    return await ranked_products(db, user_id, counts, request.app.state.model)


@router.get("/recommendations")
async def recommendations(
    products: Annotated[list[Product], Depends(feed)],
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
) -> list[ProductOut]:
    """Доступные товары с учётом интересов или популярности для нового посетителя."""
    return [ProductOut.model_validate(p) for p in products[:limit]]
