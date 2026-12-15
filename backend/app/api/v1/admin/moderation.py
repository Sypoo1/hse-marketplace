from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, true

from app.api.dependencies.auth import Admin
from app.db.session import DB
from app.models.catalog import Product
from app.schemas.catalog import ManagedProduct, ProductFilters, Visibility
from app.schemas.common import Id, Page
from app.services.catalog import product_page, save_product

router = APIRouter(prefix="/admin/products", tags=["Модерация товаров"])


@router.get("")
async def products(
    filters: Annotated[ProductFilters, Query()], admin: Admin, db: DB
) -> Page[ManagedProduct]:
    return await product_page(db, filters, true(), ManagedProduct)


@router.patch("/{product_id}")
async def visibility(product_id: Id, data: Visibility, admin: Admin, db: DB) -> ManagedProduct:
    """Скрытие администратором независимо от публикации продавцом."""
    product = await db.scalar(
        select(Product)
        .where(Product.id == product_id, ~Product.is_deleted)
        .with_for_update(of=Product)
    )
    if product is None:
        raise HTTPException(404, "Товар не найден")
    product.is_hidden = data.is_hidden
    return await save_product(db, product)
