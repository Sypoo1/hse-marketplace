from datetime import datetime

from fastapi import APIRouter
from sqlalchemy import select

from app.api.dependencies.auth import Current
from app.api.openapi import AUTH_REQUIRED
from app.db.session import DB
from app.models.catalog import Product
from app.models.views import ProductView
from app.schemas.catalog import ProductOut
from app.schemas.common import Output
from app.services.catalog import visible

router = APIRouter(tags=["История"])


class Viewed(Output):
    product: ProductOut
    visits: int
    viewed_at: datetime


@router.get("/users/me/views", summary="Посмотреть историю просмотров", responses=AUTH_REQUIRED)
async def history(account: Current, db: DB) -> list[Viewed]:
    rows = await db.execute(
        select(Product, ProductView)
        .join(ProductView, ProductView.product_id == Product.id)
        .where(ProductView.user_id == account.user.id, visible())
        .order_by(ProductView.viewed_at.desc(), Product.id.desc())
    )
    return [
        Viewed(product=ProductOut.model_validate(p), visits=v.visits, viewed_at=v.viewed_at)
        for p, v in rows
    ]
