from dataclasses import dataclass
from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cart import Cart, CartItem
from app.models.catalog import Product
from app.schemas.cart import AddItem, CartFilters, CartLine, CartPage, CartSummary
from app.schemas.catalog import ProductOut
from app.services.catalog import published_product


@dataclass(frozen=True)
class Entry:
    product: Product
    quantity: int

    def line(self) -> CartLine:
        p = self.product
        shown = p.is_published and not p.is_deleted and not p.is_hidden
        issue = None
        if not shown:
            issue = "Товар снят с продажи. Удалите позицию"
        elif p.stock < self.quantity:
            issue = f"Доступно только {p.stock} шт."
        return CartLine(
            product_id=p.id,
            product=ProductOut.model_validate(p) if shown else None,
            quantity=self.quantity,
            subtotal=p.price * self.quantity if not issue else 0,
            issue=issue,
        )

    def matches(self, filters: CartFilters) -> bool:
        return (
            filters.category_id is None or self.product.category_id == filters.category_id
        ) and (filters.seller_id is None or self.product.seller_id == filters.seller_id)


async def lock_cart(db: AsyncSession, user_id: int) -> int:
    # Все изменения и оформление у покупателя идут через одну и ту же блокировку.
    await db.execute(
        insert(Cart)
        .values(user_id=user_id)
        .on_conflict_do_nothing(index_elements=[Cart.user_id])
    )
    result = await db.execute(select(Cart.id).where(Cart.user_id == user_id).with_for_update())
    return result.scalar_one()


async def entries(db: AsyncSession, user_id: int, *, lock_stock: bool = False) -> list[Entry]:
    query = (
        select(Product, CartItem.quantity)
        .join(CartItem, Product.id == CartItem.product_id)
        .join(Cart, Cart.id == CartItem.cart_id)
        .where(Cart.user_id == user_id)
        .order_by(Product.id)
    )
    if lock_stock:
        # Разные корзины блокируют товары в одном и том же порядке.
        query = query.with_for_update(of=Product)
    return [Entry(product, quantity) for product, quantity in await db.execute(query)]


def cart_version(rows: list[Entry]) -> str:
    # Цена берётся с сервера. Подпись состава не зависит от пагинации и фильтров.
    contents = "|".join(f"{r.product.id}:{r.quantity}:{r.product.price}" for r in rows)
    return sha256(contents.encode()).hexdigest()


def summary(rows: list[Entry]) -> CartSummary:
    lines = [row.line() for row in rows]
    return CartSummary(
        items=lines,
        cart_version=cart_version(rows),
        total_quantity=sum(line.quantity for line in lines),
        cart_total=sum(line.subtotal for line in lines),
        checkout_ready=bool(lines) and all(line.issue is None for line in lines),
    )


def page(rows: list[Entry], filters: CartFilters) -> CartPage:
    cart = summary(rows)
    matching = [
        line for row, line in zip(rows, cart.items, strict=True) if row.matches(filters)
    ]
    return CartPage(
        **cart.model_dump(exclude={"items"}),
        items=matching[filters.offset : filters.offset + filters.size],
        total=len(matching),
        page=filters.page,
        size=filters.size,
        filtered_total=sum(line.subtotal for line in matching),
    )


async def set_quantity(db: AsyncSession, user_id: int, item: AddItem, *, add: bool) -> None:
    product_id, quantity = item.product_id, item.quantity
    cart_id = await lock_cart(db, user_id)
    row = await db.get(CartItem, (cart_id, product_id))
    if row is None and not add:
        raise HTTPException(404, "Позиции нет в корзине")
    product = await published_product(db, product_id)
    if row is not None and add:
        quantity += row.quantity
    if quantity > min(product.stock, 99):
        raise HTTPException(409, f"Доступно для заказа {min(product.stock, 99)} шт.")
    if row is None:
        row = CartItem(cart_id=cart_id, product_id=product_id)
        db.add(row)
    row.quantity = quantity
    await db.commit()
