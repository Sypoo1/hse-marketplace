from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import Shop
from app.api.dependencies.cache import Store
from app.api.openapi import INVALID_INPUT, SELLER_REQUIRED, problem
from app.db.session import DB
from app.models.cart import PickupPoint
from app.models.orders import Order, SellerOrder
from app.schemas.common import Id
from app.schemas.orders import PartOut, SaleOut, StatusUpdate
from app.schemas.pickup import PickupOut
from app.services.events import notify_order

router = APIRouter(prefix="/seller/orders", tags=["Продажи"], responses=SELLER_REQUIRED)
NEXT_STATUS = {"new": "ready", "ready": "received"}


@router.get("", summary="Посмотреть заказы своего магазина")
async def sales(shop: Shop, db: DB) -> list[SaleOut]:
    # Не загружаем соседние части заказа и сведения об их суммах.
    rows = await db.execute(
        select(SellerOrder, Order.recipient, Order.paid_at, PickupPoint)
        .join(Order, Order.id == SellerOrder.order_id)
        .join(PickupPoint, PickupPoint.id == Order.pickup_point_id)
        .where(SellerOrder.seller_id == shop.id)
        .order_by(SellerOrder.id.desc())
    )
    return [
        SaleOut(
            part=PartOut.model_validate(part),
            recipient=recipient,
            paid_at=paid_at,
            pickup_point=PickupOut.model_validate(pickup),
        )
        for part, recipient, paid_at, pickup in rows
    ]


async def lock_shop_part(part_id: Id, shop: Shop, db: DB) -> SellerOrder:
    part = await db.scalar(
        select(SellerOrder)
        .where(SellerOrder.id == part_id, SellerOrder.seller_id == shop.id)
        .with_for_update(of=SellerOrder)
    )
    if not part:
        raise HTTPException(404, "Заказ магазина не найден")
    return part


@router.patch(
    "/{part_id}",
    summary="Изменить статус своей части заказа",
    responses={
        **INVALID_INPUT,
        404: problem("Часть заказа не найдена в вашем магазине"),
        409: problem("Нельзя пропустить этап или вернуться к предыдущему статусу"),
    },
)
async def update_status(
    part: Annotated[SellerOrder, Depends(lock_shop_part)],
    data: StatusUpdate,
    db: DB,
    cache: Store,
) -> PartOut:
    """Для `part_id` возьмите `part.id` из `GET /api/v1/seller/orders`.
    Меняйте статус по порядку от `new` к `ready`, затем к `received`.
    """
    if NEXT_STATUS.get(part.status) != data.status:
        raise HTTPException(409, "Нельзя пропустить этап или вернуть заказ назад")
    part.status = data.status
    result = PartOut.model_validate(part)
    await db.commit()
    await notify_order(cache, result.order_id)
    return result
