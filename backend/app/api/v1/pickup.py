from fastapi import APIRouter
from sqlalchemy import select

from app.api.dependencies.auth import Admin
from app.api.openapi import ADMIN_REQUIRED, INVALID_INPUT, problem
from app.db.session import DB
from app.models.cart import PickupPoint
from app.schemas.pickup import PickupCreate, PickupOut

router = APIRouter(tags=["Пункты выдачи"])


@router.get("/pickup-points", summary="Получить список пунктов выдачи")
async def pickup_points(db: DB) -> list[PickupOut]:
    rows = await db.scalars(select(PickupPoint).order_by(PickupPoint.id))
    return [PickupOut.model_validate(p) for p in rows]


@router.post(
    "/admin/pickup-points",
    status_code=201,
    summary="Добавить пункт выдачи",
    responses={
        **ADMIN_REQUIRED,
        **INVALID_INPUT,
        409: problem("Пункт с таким названием и адресом уже существует"),
    },
)
async def add_point(data: PickupCreate, admin: Admin, db: DB) -> PickupOut:
    point = PickupPoint(**data.model_dump())
    db.add(point)
    await db.commit()
    return PickupOut.model_validate(point)
