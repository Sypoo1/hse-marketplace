from fastapi import APIRouter, HTTPException
from pydantic import StrictBool
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.api.dependencies.auth import Admin
from app.api.openapi import ADMIN_REQUIRED, INVALID_INPUT, problem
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


@router.get("/promotions", summary="Получить баннер витрины")
async def promotions(db: DB) -> list[Banner]:
    """Если баннер выключен или товара нет в продаже, список пуст."""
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


@router.get(
    "/admin/promotions/banner", summary="Посмотреть настройки баннера", responses=ADMIN_REQUIRED
)
async def settings(admin: Admin, db: DB) -> BannerSettings | None:
    banner = await db.get(Promotion, 1)
    if banner is None:
        return None
    return BannerSettings.model_validate(banner, from_attributes=True)


@router.put(
    "/admin/promotions/banner",
    summary="Настроить баннер",
    responses={
        **ADMIN_REQUIRED,
        **INVALID_INPUT,
        404: problem("Товар не найден"),
        409: problem("Для активного баннера выберите товар в продаже"),
    },
)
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
