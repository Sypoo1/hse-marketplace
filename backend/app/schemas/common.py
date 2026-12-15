from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


class Input(BaseModel):
    # Любое лишнее поле, включая is_admin или seller_id, означает ошибку клиента.
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def reject_nul(cls, value: object) -> object:
        # PostgreSQL не принимает строки с нулевым байтом.
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Недопустимый символ")
        return value


class Patch(Input):
    @model_validator(mode="after")
    def nonempty_patch(self) -> Self:
        if not self.model_fields_set or any(
            getattr(self, key) is None for key in self.model_fields_set
        ):
            raise ValueError("Укажите изменяемые поля без null")
        return self


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


Id = Annotated[int, Field(gt=0, le=2_147_483_647)]
# В строке запроса ID приходит текстом. В JSON принимаем только целые числа.
BodyId = Annotated[Id, Field(strict=True)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Pagination(Input):
    page: int = Field(default=1, ge=1, le=1_000_000)
    size: int = Field(default=24, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class Page[T](Output):
    items: list[T]
    total: int
    page: int
    size: int
