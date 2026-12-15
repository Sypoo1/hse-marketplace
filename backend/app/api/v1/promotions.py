from fastapi import APIRouter, HTTPException
from pydantic import StrictBool
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.api.dependencies.auth import Admin
from app.db.session import DB
from app.models.catalog import Product
from app.models.promotions import Promotion
from app.schemas.catalog import ProductOut
from app.schemas.common import BodyId, Input, Label, Output
from app.services.catalog import visible

router = APIRouter(tags=["Баннер"])


class BannerSettings(Input):
    product_id: BodyId
    title: Label
    is_active: StrictBool


class Banner(Output):
    title: str
    product: ProductOut


@router.get("/promotions")
async def promotions(db: DB) -> list[Banner]:
    row = (
        await db.execute(
            select(Promotion.title, Product)
            .join(Product, Product.id == Promotion.product_id)
            .where(Promotion.is_active, visible(), Product.stock > 0)
        )
    ).one_or_none()
    if not row:
        return []
    return [Banner(title=row[0], product=ProductOut.model_validate(row[1]))]


@router.get("/admin/promotions/banner")
async def settings(admin: Admin, db: DB) -> BannerSettings | None:
    banner = await db.get(Promotion, 1)
    if banner is None:
        return None
    return BannerSettings.model_validate(banner, from_attributes=True)


@router.put("/admin/promotions/banner")
async def set_banner(data: BannerSettings, admin: Admin, db: DB) -> BannerSettings:
    product = await db.get(Product, data.product_id)
    if product is None or product.is_deleted:
        raise HTTPException(404, "Товар не найден")
    if data.is_active and not product.available:
        raise HTTPException(409, "Выберите товар в продаже")
    fields = data.model_dump()
    await db.execute(
        insert(Promotion)
        .values(id=1, **fields)
        .on_conflict_do_update(index_elements=[Promotion.id], set_=fields)
    )
    await db.commit()
    return data
