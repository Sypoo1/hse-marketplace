from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Product, Review
from app.models.orders import Order, OrderItem, SellerOrder
from app.schemas.reviews import ReviewOut


async def can_review(db: AsyncSession, user_id: int, product: Product) -> bool:
    if user_id == product.seller.owner_id:
        return False
    # Достаточно получения части заказа именно с этой карточкой.
    received = (
        select(OrderItem.product_id)
        .join(SellerOrder, SellerOrder.id == OrderItem.seller_order_id)
        .join(Order, Order.id == SellerOrder.order_id)
        .where(
            OrderItem.product_id == product.id,
            Order.user_id == user_id,
            SellerOrder.status == "received",
        )
    )
    return bool(await db.scalar(select(received.exists())))


async def verify_purchase(db: AsyncSession, user_id: int, product: Product) -> None:
    if not await can_review(db, user_id, product):
        raise HTTPException(403, "Нужна полученная покупка у другого продавца")


def to_review(review: Review, author: str) -> ReviewOut:
    return ReviewOut(
        id=review.id,
        stars=review.stars,
        text=review.text,
        created_at=review.created_at,
        author=author,
    )
