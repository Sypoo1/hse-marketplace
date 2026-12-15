from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.schemas.common import Input, Output, Patch

Stars = Annotated[int, Field(strict=True, ge=1, le=5)]
ReviewText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)
]


class ReviewCreate(Input):
    stars: Stars
    text: ReviewText


class ReviewEdit(Patch):
    stars: Stars | None = None
    text: ReviewText | None = None


class ReviewOut(Output):
    id: int
    stars: int
    text: str
    created_at: datetime
    author: str


class Reviews(Output):
    items: list[ReviewOut]
    eligible: bool
    my_review_id: int | None
