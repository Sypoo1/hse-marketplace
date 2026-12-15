"""При первом запуске наполняем пустую БД одной транзакцией."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.db.session import make_engine
from app.models import (
    Category,
    Order,
    PickupPoint,
    Product,
    ProductView,
    Promotion,
    Review,
    Seller,
    User,
)
from app.services.auth import hasher
from app.services.cart import Entry, cart_version
from app.services.checkout import split_order

DEMO_PASSWORD = "market-demo"
CATALOG = Path(__file__).with_name("catalog.json")
READERS = ["Анна", "Марат", "Максим", "Дарья", "Никита", "Катя"]
COMMENTS = [
    "Всё подошло, забрала в пункте рядом с домом.",
    "Пришло в целой упаковке. Пользуюсь уже неделю.",
    "Заказ приехал вовремя, как на фотографии.",
    "Подарок понравился. Взяла бы ещё раз.",
    "В целом доволен, упаковка немного помялась.",
]


async def user(
    db: AsyncSession, login: str, name: str, password: str, *, admin: bool = False
) -> User:
    account = User(
        login=login,
        first_name=name,
        last_name="Демо",
        password_hash=await run_in_threadpool(hasher.hash, password),
        is_admin=admin,
    )
    db.add(account)
    await db.flush()
    return account


async def load_catalog(db: AsyncSession, shops: dict[str, Seller]) -> list[tuple[Product, str]]:
    categories = {c.name: c.id for c in await db.scalars(select(Category))}
    raw = await run_in_threadpool(CATALOG.read_text, encoding="utf-8")
    products = []
    for i, record in enumerate(json.loads(raw)):
        product = Product(
            seller=shops[record["shop"]],
            category_id=categories[record["category"]],
            name=record["name"],
            description=record["description"],
            price=record["price"],
            image_path="demo/" + record["photo"],
            stock=14 + i % 9,
            is_published=True,
        )
        db.add(product)
        products.append((product, record["review"]))
    await db.flush()
    return products


async def add_history(
    db: AsyncSession, products: list[tuple[Product, str]], points: list[PickupPoint]
) -> None:
    # Каждый отзыв относится к настоящей полученной позиции демонстрационного заказа.
    for n, name in enumerate(READERS):
        reader = await user(db, f"reader{n}", name, token_urlsafe())
        paid = datetime.now(UTC) - timedelta(days=n + 4)
        rows = []
        for i, (product, comment) in enumerate(products):
            if n >= max(1, 6 - i // 4):
                continue
            rows.append(Entry(product, 1))
            db.add(
                ProductView(user_id=reader.id, product_id=product.id, visits=1, viewed_at=paid)
            )
            db.add(
                Review(
                    user_id=reader.id,
                    product_id=product.id,
                    stars=4 if (i + n) % 4 == 0 else 5,
                    text=comment if n == 0 else COMMENTS[n - 1],
                    created_at=paid + timedelta(days=2),
                )
            )
        version = cart_version(rows)
        parts = split_order(rows)
        for part in parts:
            part.status = "received"
        db.add(
            Order(
                user_id=reader.id,
                recipient=f"{name} Демо",
                paid_at=paid,
                request_key=uuid4(),
                cart_version=version,
                pickup_point=points[n % 2],
                parts=parts,
            )
        )
        await db.flush()


async def seed(db: AsyncSession, settings: Settings) -> None:
    # Не перезаписываем пароль, цену или остатки при повторном запуске Compose.
    if await db.scalar(select(User.id).limit(1)) is not None:
        return
    if not settings.demo:
        if settings.admin_password:
            password = settings.admin_password.get_secret_value()
            if not 8 <= len(password) <= 128:
                raise ValueError("Пароль администратора должен содержать от 8 до 128 символов")
            await user(db, "admin", "Администратор", password, admin=True)
        return
    await user(db, "admin", "Владелец", DEMO_PASSWORD, admin=True)
    await user(db, "buyer", "Алексей", DEMO_PASSWORD)
    await user(db, "buyer2", "Ольга", DEMO_PASSWORD)
    shops = {}
    for login, owner, name in [("tech", "Илья", "TechStore"), ("urban", "Елена", "UrbanShop")]:
        account = await user(db, login, owner, DEMO_PASSWORD)
        shops[name] = Seller(owner_id=account.id, name=name)
    db.add_all(shops.values())
    points = [
        PickupPoint(name="На Покровке", address="Москва, ул. Покровка, 12"),
        PickupPoint(name="На Ордынке", address="Москва, ул. Большая Ордынка, 25"),
    ]
    db.add_all(points)
    products = await load_catalog(db, shops)
    featured = next(p for p, _ in products if p.image_path == "demo/headphones.webp")
    db.add(Promotion(id=1, title="Товар недели", product_id=featured.id, is_active=True))
    await add_history(db, products, points)


async def main() -> None:
    settings = Settings()
    engine = make_engine(settings.database_url)
    try:
        async with AsyncSession(engine) as db, db.begin():
            await seed(db, settings)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
