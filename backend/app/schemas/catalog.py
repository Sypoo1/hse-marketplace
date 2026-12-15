from typing import Annotated, Literal, Self

from pydantic import Field, PositiveInt, StringConstraints, model_validator

from app.schemas.auth import SellerOut
from app.schemas.common import Id, Input, Output, Pagination

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
]
Price = Annotated[
    PositiveInt, Field(strict=True, le=100_000_000, description="Цена в копейках")
]
Stock = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]


class ProductFilters(Pagination):
    q: str = Field(default="", max_length=120)
    category_id: Id | None = None
    seller_id: Id | None = None
    min_price: int | None = Field(default=None, ge=0, le=100_000_000)
    max_price: int | None = Field(default=None, ge=0, le=100_000_000)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    in_stock: bool = False
    sort: Literal["new", "price_asc", "price_desc", "rating"] = "new"

    @model_validator(mode="after")
    def check_range(self) -> Self:
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("Неверный диапазон цен")
        return self


class Visibility(Input):
    is_hidden: bool


class CategoryOut(Output):
    id: int
    name: str


class ProductCreate(Input):
    name: Name
    description: Description
    category_id: Id
    price: Price
    stock: Stock
    is_published: bool = False


class ProductPatch(Input):
    name: Name | None = None
    description: Description | None = None
    category_id: Id | None = None
    price: Price | None = None
    stock: Stock | None = None
    is_published: bool | None = None

    @model_validator(mode="after")
    def nonempty_patch(self) -> Self:
        if not self.model_fields_set or any(
            getattr(self, key) is None for key in self.model_fields_set
        ):
            raise ValueError("Укажите изменяемые поля без null")
        return self


class ProductOut(Output):
    id: int
    name: str
    description: str
    price: int
    stock: int
    image_url: str | None
    category: CategoryOut
    seller: SellerOut
    rating: float
    review_count: int
    available: bool


class ManagedProduct(ProductOut):
    is_hidden: bool
    is_published: bool
