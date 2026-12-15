from fastapi import APIRouter
from sqlalchemy import select

from app.api.dependencies.auth import Admin
from app.db.session import DB
from app.models.orders import Order
from app.schemas.orders import OrderOut

router = APIRouter(prefix="/admin/orders", tags=["Заказы площадки"])


@router.get("")
async def all_orders(admin: Admin, db: DB) -> list[OrderOut]:
    orders = await db.scalars(select(Order).order_by(Order.id.desc()))
    return [OrderOut.model_validate(order) for order in orders]
