from typing import Annotated

from pydantic import StringConstraints

from app.schemas.common import Input, Label, Output


class PickupCreate(Input):
    name: Label
    address: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]


class PickupOut(Output):
    id: int
    name: str
    address: str
