from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.catalog import Product
from app.models.views import ProductView
from app.services.catalog import visible
from app.services.ranking import features, predict

if TYPE_CHECKING:
    from catboost import CatBoostClassifier


async def history(db: AsyncSession, user_id: int | None) -> tuple[set[int], Counter[int]]:
    interests: Counter[int] = Counter()
    viewed: set[int] = set()
    if user_id is not None:
        rows = await db.execute(
            select(ProductView.product_id, Product.category_id, ProductView.visits)
            .join(Product, Product.id == ProductView.product_id)
            .where(ProductView.user_id == user_id)
        )
        for product_id, category, visits in rows:
            interests[category] += visits
            viewed.add(product_id)
    return viewed, interests


async def ranked_products(
    db: AsyncSession,
    user_id: int | None,
    counts: dict[int, int],
    model: CatBoostClassifier | None,
) -> list[Product]:
    seen, interests = await history(db, user_id)
    candidates = list(
        await db.scalars(
            select(Product)
            .where(visible(), Product.stock > 0, Product.id.not_in(seen))
            .order_by(Product.id)
        )
    )
    total = interests.total()
    # Сортируем небольшой учебный каталог целиком. При равной оценке порядок стабилен.
    candidates.sort(key=lambda p: (counts.get(p.id, 0), p.rating), reverse=True)
    if not candidates or not total or model is None:
        return candidates
    rows = [
        features(interests[p.category_id] / total, float(p.rating), counts.get(p.id, 0))
        for p in candidates
    ]
    scores = await run_in_threadpool(predict, model, rows)
    if scores is None:
        return candidates
    ranked = sorted(
        zip(scores, candidates, strict=True), key=lambda pair: pair[0], reverse=True
    )
    return [product for _, product in ranked]
