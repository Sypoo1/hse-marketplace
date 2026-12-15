from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Input(BaseModel):
    # Любое лишнее поле, включая is_admin или seller_id, означает ошибку клиента.
    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


Id = Annotated[int, Field(gt=0, le=2_147_483_647)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Page[T](Output):
    items: list[T]
    total: int
    page: int
    size: int
