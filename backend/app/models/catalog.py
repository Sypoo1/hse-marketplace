from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, func, select
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.db.base import Base
from app.models.accounts import Seller


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("product_id", "user_id"),
        CheckConstraint("stars BETWEEN 1 AND 5", name="stars"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    stars: Mapped[int]
    text: Mapped[str] = mapped_column(String(1500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price > 0", name="price"),
        CheckConstraint("stock >= 0", name="stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("sellers.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(4000))
    price: Mapped[int]
    stock: Mapped[int]
    is_published: Mapped[bool] = mapped_column(default=False)
    is_hidden: Mapped[bool] = mapped_column(default=False)
    is_deleted: Mapped[bool] = mapped_column(default=False)
    image_path: Mapped[str | None] = mapped_column(String(180))

    category: Mapped[Category] = relationship(lazy="joined", innerjoin=True)
    seller: Mapped[Seller] = relationship(lazy="joined", innerjoin=True)

    # Одно определение рейтинга для карточки, сортировки и рекомендаций.
    rating = column_property(
        select(func.coalesce(func.round(func.avg(Review.stars), 1), 0))
        .where(Review.product_id == id)
        .correlate_except(Review)
        .scalar_subquery()
    )
    review_count = column_property(
        select(func.count(Review.id))
        .where(Review.product_id == id)
        .correlate_except(Review)
        .scalar_subquery()
    )

    @property
    def image_url(self) -> str | None:
        return f"/media/{self.image_path}" if self.image_path else None

    @property
    def available(self) -> bool:
        return (
            self.is_published and not self.is_hidden and not self.is_deleted and self.stock > 0
        )
