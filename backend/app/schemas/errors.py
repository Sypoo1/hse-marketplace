from pydantic import BaseModel

from app.schemas.cart import CartSummary


class ApiProblem(BaseModel):
    detail: str
    fields: list[str] | None = None


class CartChanged(BaseModel):
    message: str
    cart: CartSummary


class CheckoutConflict(BaseModel):
    detail: str | CartChanged
