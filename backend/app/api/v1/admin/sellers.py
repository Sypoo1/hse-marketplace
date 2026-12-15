from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import Admin
from app.db.session import DB
from app.models.accounts import Seller, User
from app.schemas.auth import SellerCreate, SellerOut

router = APIRouter(prefix="/admin/sellers", tags=["Магазины"])


@router.get("")
async def list_sellers(admin: Admin, db: DB) -> list[SellerOut]:
    sellers = await db.scalars(select(Seller).order_by(Seller.name))
    return [SellerOut.model_validate(seller) for seller in sellers]


@router.post("", status_code=201)
async def add_seller(data: SellerCreate, admin: Admin, db: DB) -> SellerOut:
    """Назначить владельцем магазина зарегистрированного покупателя."""
    owner = await db.scalar(select(User).where(User.login == data.login))
    if owner is None:
        raise HTTPException(404, "Пользователь не найден")
    seller = Seller(name=data.name, owner_id=owner.id)
    db.add(seller)
    await db.commit()
    return SellerOut.model_validate(seller)
