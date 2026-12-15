from fastapi import HTTPException
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Category, Product


def visible():
    return and_(Product.is_published, ~Product.is_hidden, ~Product.is_deleted)


async def published_product(db: AsyncSession, product_id: int) -> Product:
    product = await db.scalar(select(Product).where(Product.id == product_id, visible()))
    if product is None:
        raise HTTPException(404, "Товар не найден")
    return product


async def seller_product(
    db: AsyncSession, product_id: int, seller_id: int, *, lock: bool = False
) -> Product:
    query = select(Product).where(
        Product.id == product_id, Product.seller_id == seller_id, ~Product.is_deleted
    )
    if lock:
        query = query.with_for_update(of=Product)
    product = await db.scalar(query)
    if product is None:
        raise HTTPException(404, "Товар магазина не найден")
    return product


async def check_category(db: AsyncSession, category_id: int) -> None:
    if await db.get(Category, category_id) is None:
        raise HTTPException(422, "Выберите категорию из списка")
