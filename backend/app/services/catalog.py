from fastapi import HTTPException
from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Category, Product
from app.schemas.catalog import ManagedProduct, ProductFilters, ProductOut
from app.schemas.common import Page


async def save_product(db: AsyncSession, product: Product) -> ManagedProduct:
    await db.flush()
    # После flush вычисляемые рейтинг и число отзывов нужно загрузить явно.
    await db.refresh(product)
    result = ManagedProduct.model_validate(product)
    await db.commit()
    return result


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


async def product_page[T: ProductOut](
    db: AsyncSession, filters: ProductFilters, scope: ColumnElement[bool], schema: type[T]
) -> Page[T]:
    """Ограничение по магазину или публикации задаёт вызывающий обработчик."""
    clauses = [~Product.is_deleted, scope]
    if filters.q:
        clauses.append(
            or_(
                Product.name.icontains(filters.q, autoescape=True),
                Product.description.icontains(filters.q, autoescape=True),
            )
        )
    if filters.category_id is not None:
        clauses.append(Product.category_id == filters.category_id)
    if filters.seller_id is not None:
        clauses.append(Product.seller_id == filters.seller_id)
    if filters.min_price is not None:
        clauses.append(Product.price >= filters.min_price)
    if filters.max_price is not None:
        clauses.append(Product.price <= filters.max_price)
    if filters.min_rating is not None:
        clauses.append(Product.rating >= filters.min_rating)
    if filters.in_stock:
        clauses.append(Product.stock > 0)

    order = {
        "new": Product.id.desc(),
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
        "rating": Product.rating.desc(),
    }[filters.sort]
    total = await db.scalar(select(func.count()).select_from(Product).where(*clauses))
    rows = await db.scalars(
        select(Product)
        .where(*clauses)
        .order_by(order, Product.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    )
    return Page[T](
        items=[schema.model_validate(p) for p in rows],
        total=total or 0,
        page=filters.page,
        size=filters.size,
    )
