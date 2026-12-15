from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.accounts import Seller
from app.models.cart import PickupPoint


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (UniqueConstraint("user_id", "request_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    recipient: Mapped[str] = mapped_column(String(120))
    pickup_point_id: Mapped[int] = mapped_column(ForeignKey("pickup_points.id"))
    paid_at: Mapped[datetime] = mapped_column(server_default=func.now())
    request_key: Mapped[UUID]
    cart_version: Mapped[str] = mapped_column(String(64))

    pickup_point: Mapped[PickupPoint] = relationship(lazy="joined", innerjoin=True)
    parts: Mapped[list[SellerOrder]] = relationship(lazy="selectin", order_by="SellerOrder.id")

    @property
    def total(self) -> int:
        return sum(part.total for part in self.parts)


class SellerOrder(Base):
    __tablename__ = "seller_orders"
    __table_args__ = (
        UniqueConstraint("order_id", "seller_id"),
        CheckConstraint("status IN ('new','ready','received')", name="status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="new")

    seller: Mapped[Seller] = relationship(lazy="joined", innerjoin=True)
    items: Mapped[list[OrderItem]] = relationship(
        lazy="selectin", order_by="OrderItem.product_id"
    )

    @property
    def total(self) -> int:
        return sum(item.price * item.quantity for item in self.items)


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity BETWEEN 1 AND 99", name="quantity"),
        CheckConstraint("price > 0", name="price"),
    )

    seller_order_id: Mapped[int] = mapped_column(
        ForeignKey("seller_orders.id"), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    # Цена и название относятся к моменту оплаты и сохраняются при изменении карточки.
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[int]
    quantity: Mapped[int]
