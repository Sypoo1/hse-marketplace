from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies.auth import Shop
from app.db.session import DB
from app.models.catalog import Product
from app.schemas.catalog import ManagedProduct, ProductCreate, ProductFilters, ProductPatch
from app.schemas.common import Id, Page
from app.services.catalog import check_category, product_page, save_product, seller_product

router = APIRouter(prefix="/seller/products", tags=["Товары магазина"])


@router.get("")
async def list_products(
    filters: Annotated[ProductFilters, Query()], shop: Shop, db: DB
) -> Page[ManagedProduct]:
    return await product_page(db, filters, Product.seller_id == shop.id, ManagedProduct)


@router.post("", status_code=201)
async def add_product(data: ProductCreate, shop: Shop, db: DB) -> ManagedProduct:
    await check_category(db, data.category_id)
    product = Product(seller_id=shop.id, **data.model_dump())
    db.add(product)
    return await save_product(db, product)


@router.get("/{product_id}")
async def get_product(product_id: Id, shop: Shop, db: DB) -> ManagedProduct:
    return ManagedProduct.model_validate(await seller_product(db, product_id, shop.id))


@router.patch("/{product_id}")
async def edit_product(
    product_id: Id, data: ProductPatch, shop: Shop, db: DB
) -> ManagedProduct:
    product = await seller_product(db, product_id, shop.id, lock=True)
    if data.category_id is not None:
        await check_category(db, data.category_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    return await save_product(db, product)


@router.delete("/{product_id}", status_code=204)
async def remove_product(product_id: Id, shop: Shop, db: DB) -> None:
    product = await seller_product(db, product_id, shop.id, lock=True)
    # Позиции оформленных заказов сохраняют внешние ключи.
    product.is_deleted = True
    product.is_published = False
    await db.commit()
