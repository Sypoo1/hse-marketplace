from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProductView(Base):
    __tablename__ = "product_views"
    __table_args__ = (CheckConstraint("visits>0", name="visits"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"), primary_key=True, index=True
    )
    visits: Mapped[int] = mapped_column(default=1)
    viewed_at: Mapped[datetime] = mapped_column(server_default=func.now())
