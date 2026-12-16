from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.schemas.auth import SellerOut
from app.schemas.common import BodyId, Input, Output
from app.schemas.pickup import PickupOut


class Checkout(Input):
    recipient: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=2, max_length=120),
        Field(examples=["Тестовый покупатель"]),
    ]
    pickup_point_id: BodyId
    cart_version: str = Field(
        pattern=r"^[a-f0-9]{64}$",
        description="Замените пример значением cart_version из GET /api/v1/cart.",
    )


class OrderLine(Output):
    product_id: int
    name: str
    price: int
    quantity: int


DeliveryStatus = Literal["new", "ready", "received"]


class PartOut(Output):
    id: int
    order_id: int
    seller: SellerOut
    status: DeliveryStatus
    items: list[OrderLine]
    total: int


class SaleOut(Output):
    recipient: str
    pickup_point: PickupOut
    paid_at: datetime
    part: PartOut


class StatusUpdate(Input):
    status: DeliveryStatus


class OrderOut(Output):
    id: int
    recipient: str
    pickup_point: PickupOut
    paid_at: datetime
    total: int
    parts: list[PartOut]
