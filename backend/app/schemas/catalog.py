from typing import Annotated, Self

from pydantic import Field, PositiveInt, StringConstraints, model_validator

from app.schemas.auth import SellerOut
from app.schemas.common import Id, Input, Output

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
]
Price = Annotated[
    PositiveInt, Field(strict=True, le=100_000_000, description="Цена в копейках")
]
Stock = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]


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
