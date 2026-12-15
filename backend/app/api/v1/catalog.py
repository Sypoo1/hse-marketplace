from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.dependencies.auth import Viewer
from app.api.dependencies.cache import Store
from app.db.session import DB
from app.models.catalog import Category
from app.schemas.catalog import CategoryOut, ProductFilters, ProductOut
from app.schemas.common import Id, Page
from app.services.catalog import product_page, published_product, visible
from app.services.views import record_view

router = APIRouter(tags=["Витрина"])


@router.get("/categories")
async def categories(db: DB) -> list[CategoryOut]:
    rows = await db.scalars(select(Category).order_by(Category.id))
    return [CategoryOut.model_validate(c) for c in rows]


@router.get("/products")
async def products(filters: Annotated[ProductFilters, Query()], db: DB) -> Page[ProductOut]:
    return await product_page(db, filters, visible(), ProductOut)


@router.get("/products/{product_id}")
async def detail(product_id: Id, viewer: Viewer, db: DB, cache: Store) -> ProductOut:
    """Открыть товар и отметить просмотр в истории вошедшего покупателя."""
    product = ProductOut.model_validate(await published_product(db, product_id))
    if viewer:
        await record_view(db, cache, viewer.user.id, product.id)
    return product
