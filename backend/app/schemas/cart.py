from typing import Annotated

from pydantic import Field

from app.schemas.catalog import ProductOut
from app.schemas.common import BodyId, Id, Input, Output, Pagination


class CartFilters(Pagination):
    category_id: Id | None = None
    seller_id: Id | None = None


class Quantity(Input):
    quantity: Annotated[int, Field(strict=True, ge=1, le=99)]


class AddItem(Quantity):
    product_id: BodyId


class CartLine(Output):
    product_id: int
    product: ProductOut | None
    quantity: int
    subtotal: int
    issue: str | None


class CartSummary(Output):
    items: list[CartLine]
    cart_version: str
    total_quantity: int
    cart_total: int
    checkout_ready: bool


class CartPage(CartSummary):
    page: int
    size: int
    total: int
    filtered_total: int
