from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cart import CartItem, PickupPoint
from app.models.orders import Order, OrderItem, SellerOrder
from app.schemas.errors import CartChanged
from app.schemas.orders import Checkout, OrderOut
from app.services.cart import Entry, entries, lock_cart, summary


def split_order(rows: list[Entry]) -> list[SellerOrder]:
    groups: dict[int, list[OrderItem]] = {}
    for row in rows:
        product = row.product
        product.stock -= row.quantity
        groups.setdefault(product.seller_id, []).append(
            OrderItem(
                product_id=product.id,
                name=product.name,
                price=product.price,
                quantity=row.quantity,
            )
        )
    return [SellerOrder(seller_id=seller, items=items) for seller, items in groups.items()]


def replay(order: Order, data: Checkout) -> OrderOut:
    if (
        order.cart_version != data.cart_version
        or order.recipient != data.recipient
        or order.pickup_point_id != data.pickup_point_id
    ):
        raise HTTPException(409, "Этим ключом уже оформлена другая покупка")
    return OrderOut.model_validate(order)


async def place_order(db: AsyncSession, user_id: int, data: Checkout, key: UUID) -> OrderOut:
    # Ждём параллельную покупку до проверки ключа, даже если корзина уже опустела.
    cart_id = await lock_cart(db, user_id)
    previous = await db.scalar(
        select(Order).where(Order.user_id == user_id, Order.request_key == key)
    )
    if previous:
        return replay(previous, data)
    if await db.get(PickupPoint, data.pickup_point_id) is None:
        raise HTTPException(422, "Выберите действующий пункт выдачи")

    rows = await entries(db, user_id, lock_stock=True)
    current = summary(rows)
    if not current.checkout_ready or current.cart_version != data.cart_version:
        raise HTTPException(
            409,
            detail=CartChanged(
                message="Корзина изменилась. Проверьте товары и подтвердите сумму заново.",
                cart=current,
            ).model_dump(),
        )
    order = Order(
        user_id=user_id, request_key=key, parts=split_order(rows), **data.model_dump()
    )
    db.add(order)
    await db.flush()
    await db.execute(delete(CartItem).where(CartItem.cart_id == cart_id))
    # Загружаем все связи до commit, чтобы сбой подготовки ответа тоже откатил заказ.
    saved = await db.get_one(Order, order.id, populate_existing=True)
    result = OrderOut.model_validate(saved)
    await db.commit()
    return result
