from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import Admin
from app.api.openapi import ADMIN_REQUIRED, INVALID_INPUT, problem
from app.db.session import DB
from app.models.accounts import Seller, User
from app.schemas.auth import SellerCreate, SellerOut

router = APIRouter(prefix="/admin/sellers", tags=["Магазины"], responses=ADMIN_REQUIRED)


@router.get("", summary="Получить список магазинов")
async def list_sellers(admin: Admin, db: DB) -> list[SellerOut]:
    sellers = await db.scalars(select(Seller).order_by(Seller.name))
    return [SellerOut.model_validate(seller) for seller in sellers]


@router.post(
    "",
    status_code=201,
    summary="Подключить магазин",
    responses={
        **INVALID_INPUT,
        404: problem("Нет пользователя с таким логином"),
        409: problem("Название занято или у пользователя уже есть магазин"),
    },
)
async def add_seller(data: SellerCreate, admin: Admin, db: DB) -> SellerOut:
    """Назначить владельцем магазина зарегистрированного покупателя."""
    owner = await db.scalar(select(User).where(User.login == data.login))
    if owner is None:
        raise HTTPException(404, "Пользователь не найден")
    seller = Seller(name=data.name, owner_id=owner.id)
    db.add(seller)
    await db.commit()
    return SellerOut.model_validate(seller)
