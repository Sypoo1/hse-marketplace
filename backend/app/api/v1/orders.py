from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import Current
from app.db.session import DB
from app.models.orders import Order
from app.schemas.common import Id
from app.schemas.orders import Checkout, OrderOut
from app.services.checkout import place_order

router = APIRouter(prefix="/orders", tags=["Покупки"])


@router.post("", status_code=201)
async def checkout(
    data: Checkout, idempotency_key: Annotated[UUID, Header()], account: Current, db: DB
) -> OrderOut:
    """Оплатить всю корзину. Для повтора запроса используйте прежний Idempotency-Key."""
    return await place_order(db, account.user.id, data, idempotency_key)


@router.get("")
async def history(account: Current, db: DB) -> list[OrderOut]:
    rows = await db.scalars(
        select(Order).where(Order.user_id == account.user.id).order_by(Order.id.desc())
    )
    return [OrderOut.model_validate(order) for order in rows]


@router.get("/{order_id}")
async def detail(order_id: Id, account: Current, db: DB) -> OrderOut:
    order = await db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == account.user.id)
    )
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    return OrderOut.model_validate(order)
