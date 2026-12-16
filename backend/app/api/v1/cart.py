from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies.auth import Current
from app.api.openapi import AUTH_REQUIRED, INVALID_INPUT, Responses, problem
from app.db.session import DB
from app.models.cart import CartItem
from app.schemas.cart import AddItem, CartFilters, CartPage, CartSummary, Quantity
from app.schemas.common import Id
from app.services import cart

router = APIRouter(prefix="/cart", tags=["Корзина"], responses=AUTH_REQUIRED)
QUANTITY_ERRORS: Responses = {
    **INVALID_INPUT,
    404: problem("Товар или позиция корзины не найдены"),
    409: problem("Количество превышает остаток или лимит в 99 штук"),
}


@router.get("", summary="Проверить корзину перед оформлением заказа")
async def checkout_preview(account: Current, db: DB) -> CartSummary:
    """Проверьте все позиции и сумму в копейках. Если `checkout_ready` равно `true`,
    скопируйте `cart_version` в запрос `POST /api/v1/orders`.
    """
    return cart.summary(await cart.entries(db, account.user.id))


@router.get("/items", summary="Отфильтровать позиции корзины", responses=INVALID_INPUT)
async def list_items(
    filters: Annotated[CartFilters, Query()], account: Current, db: DB
) -> CartPage:
    return cart.page(await cart.entries(db, account.user.id), filters)


@router.post("/items", status_code=201, summary="Добавить товар", responses=QUANTITY_ERRORS)
async def add_item(data: AddItem, account: Current, db: DB) -> CartSummary:
    """Повторное добавление увеличивает количество."""
    await cart.set_quantity(db, account.user.id, data, add=True)
    return await checkout_preview(account, db)


@router.patch("/items/{product_id}", summary="Задать количество", responses=QUANTITY_ERRORS)
async def edit_item(product_id: Id, data: Quantity, account: Current, db: DB) -> CartSummary:
    item = AddItem(product_id=product_id, quantity=data.quantity)
    await cart.set_quantity(db, account.user.id, item, add=False)
    return await checkout_preview(account, db)


@router.delete(
    "/items/{product_id}", status_code=204, summary="Убрать товар", responses=INVALID_INPUT
)
async def remove_item(product_id: Id, account: Current, db: DB) -> None:
    cart_id = await cart.lock_cart(db, account.user.id)
    item = await db.get(CartItem, (cart_id, product_id))
    if item is not None:
        await db.delete(item)
    await db.commit()
