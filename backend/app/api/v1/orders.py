from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.dependencies.auth import Current
from app.api.dependencies.cache import Store
from app.db.session import DB
from app.models.orders import Order
from app.schemas.common import Id
from app.schemas.errors import CheckoutConflict
from app.schemas.orders import Checkout, OrderOut
from app.services.checkout import place_order
from app.services.events import events

router = APIRouter(prefix="/orders", tags=["Покупки"])


@router.post(
    "",
    status_code=201,
    responses={
        409: {
            "model": CheckoutConflict,
            "description": "Изменилась корзина или повторно использован ключ с другими данными",
        }
    },
)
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


@router.get(
    "/{order_id}/events",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def order_events(
    order_id: Id, account: Current, db: DB, cache: Store
) -> StreamingResponse:
    """Обновления SSE для покупателя. После sync или changed запросите заказ заново."""
    owned = await db.scalar(
        select(Order.id).where(Order.id == order_id, Order.user_id == account.user.id)
    )
    if owned is None:
        raise HTTPException(404, "Заказ не найден")
    return StreamingResponse(
        events(cache, order_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
