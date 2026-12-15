from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies.auth import Viewer
from app.api.dependencies.cache import Store
from app.db.session import DB
from app.schemas.catalog import ProductOut
from app.services.popularity import popularity
from app.services.recommendations import ranked_products

router = APIRouter(tags=["Рекомендации"])


async def load_popularity(db: DB, cache: Store) -> dict[int, int]:
    # Закрываем транзакцию чтения сессии пользователя до обращения в Redis.
    await db.commit()
    return await popularity(db, cache)


@router.get("/recommendations")
async def recommendations(
    viewer: Viewer,
    counts: Annotated[dict[int, int], Depends(load_popularity)],
    db: DB,
    request: Request,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
) -> list[ProductOut]:
    """Доступные товары с учётом интересов или популярности для нового посетителя."""
    user_id = viewer.user.id if viewer else None
    products = await ranked_products(db, user_id, counts, request.app.state.model)
    return [ProductOut.model_validate(p) for p in products[:limit]]
