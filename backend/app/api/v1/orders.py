from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.dependencies.auth import Current
from app.api.dependencies.cache import Store
from app.api.openapi import AUTH_REQUIRED, INVALID_INPUT, Responses, problem
from app.db.session import DB
from app.models.orders import Order
from app.schemas.common import Id
from app.schemas.errors import CheckoutConflict
from app.schemas.orders import Checkout, OrderOut
from app.services.checkout import place_order
from app.services.events import events

router = APIRouter(prefix="/orders", tags=["Покупки"], responses=AUTH_REQUIRED)
ORDER_ERRORS: Responses = {**INVALID_INPUT, 404: problem("Заказ не найден у этого покупателя")}
IdempotencyKey = Annotated[
    UUID,
    Header(
        description=(
            "Для новой покупки создайте UUID. В папке проекта можно выполнить "
            "`docker-compose -f compose.yaml exec api python -m uuid`. "
            "При повторе запроса сохраните ключ."
        )
    ),
]


@router.post(
    "",
    status_code=201,
    summary="Оформить и оплатить всю корзину",
    responses={
        **INVALID_INPUT,
        409: {
            "model": CheckoutConflict,
            "description": "Корзина не готова, изменилась или ключ уже занят другой покупкой",
        },
    },
)
async def checkout(
    data: Checkout, idempotency_key: IdempotencyKey, account: Current, db: DB
) -> OrderOut:
    """Оплата учебная. Заказ включает товары всех магазинов в корзине.

    1. Добавьте товар через `POST /api/v1/cart/items`.
    2. Проверьте сумму в `GET /api/v1/cart`. Если `checkout_ready` равно `true`,
       замените пример `cart_version` значением из ответа.
    3. Укажите имя получателя в `recipient` и номер пункта выдачи из
       `GET /api/v1/pickup-points` в `pickup_point_id`. Введите UUID в `Idempotency-Key`.

    Если ответ потерялся, повторите запрос с тем же ключом и теми же данными.
    Если заказ уже создан, вы получите его повторно. При ошибке `409` с полем
    `detail.cart` проверьте новую корзину и подтвердите сумму заново.
    """
    return await place_order(db, account.user.id, data, idempotency_key)


@router.get("", summary="Получить список своих заказов")
async def history(account: Current, db: DB) -> list[OrderOut]:
    rows = await db.scalars(
        select(Order).where(Order.user_id == account.user.id).order_by(Order.id.desc())
    )
    return [OrderOut.model_validate(order) for order in rows]


@router.get(
    "/{order_id}", summary="Посмотреть заказ и статусы по магазинам", responses=ORDER_ERRORS
)
async def detail(order_id: Id, account: Current, db: DB) -> OrderOut:
    order = await db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == account.user.id)
    )
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    return OrderOut.model_validate(order)


@router.get(
    "/{order_id}/events",
    summary="Подписаться на изменения заказа (SSE)",
    response_class=StreamingResponse,
    responses={**ORDER_ERRORS, 200: {"content": {"text/event-stream": {}}}},
)
async def order_events(
    order_id: Id, account: Current, db: DB, cache: Store
) -> StreamingResponse:
    """Swagger UI покажет события после закрытия потока, обычно через 45 секунд.
    После `sync` или `changed` запросите актуальные статусы через
    `GET /api/v1/orders/{order_id}`. Для продолжения подписки подключитесь заново.
    """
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
