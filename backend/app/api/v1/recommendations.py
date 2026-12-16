from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.dependencies.auth import Viewer
from app.api.dependencies.cache import get_cache
from app.api.openapi import INVALID_INPUT, INVALID_TOKEN, OPTIONAL_AUTH
from app.db.session import DB
from app.schemas.catalog import ProductOut
from app.services.popularity import popularity
from app.services.recommendations import ranked_products

router = APIRouter(tags=["Рекомендации"])


@router.get(
    "/recommendations",
    summary="Получить рекомендации (вход необязателен)",
    openapi_extra=OPTIONAL_AUTH,
    responses={**INVALID_TOKEN, **INVALID_INPUT},
)
async def recommendations(
    viewer: Viewer,
    db: DB,
    request: Request,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
) -> list[ProductOut]:
    """Гости видят популярные товары. После входа подборка учитывает историю просмотров."""
    user_id = viewer.user.id if viewer else None
    if viewer:
        # Закрываем транзакцию чтения сессии до обращения в Redis.
        await db.commit()
    counts = await popularity(db, await get_cache(request))
    products = await ranked_products(db, user_id, counts, request.app.state.model)
    return [ProductOut.model_validate(p) for p in products[:limit]]
