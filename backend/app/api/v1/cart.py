from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies.auth import Current
from app.db.session import DB
from app.models.cart import CartItem
from app.schemas.cart import AddItem, CartFilters, CartPage, CartSummary, Quantity
from app.schemas.common import Id
from app.services import cart

router = APIRouter(prefix="/cart", tags=["Корзина"])


@router.get("")
async def checkout_preview(account: Current, db: DB) -> CartSummary:
    """Все позиции и итог для подтверждения заказа независимо от фильтров."""
    return cart.summary(await cart.entries(db, account.user.id))


@router.get("/items")
async def list_items(
    filters: Annotated[CartFilters, Query()], account: Current, db: DB
) -> CartPage:
    return cart.page(await cart.entries(db, account.user.id), filters)


@router.post("/items", status_code=201)
async def add_item(data: AddItem, account: Current, db: DB) -> CartSummary:
    """Повторное добавление увеличивает количество."""
    await cart.set_quantity(db, account.user.id, data, add=True)
    return await checkout_preview(account, db)


@router.patch("/items/{product_id}")
async def edit_item(product_id: Id, data: Quantity, account: Current, db: DB) -> CartSummary:
    item = AddItem(product_id=product_id, quantity=data.quantity)
    await cart.set_quantity(db, account.user.id, item, add=False)
    return await checkout_preview(account, db)


@router.delete("/items/{product_id}", status_code=204)
async def remove_item(product_id: Id, account: Current, db: DB) -> None:
    cart_id = await cart.lock_cart(db, account.user.id)
    item = await db.get(CartItem, (cart_id, product_id))
    if item is not None:
        await db.delete(item)
    await db.commit()
