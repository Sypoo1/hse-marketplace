from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.dependencies.auth import Viewer
from app.api.dependencies.cache import Store
from app.api.openapi import INVALID_INPUT, INVALID_TOKEN, OPTIONAL_AUTH, problem
from app.db.session import DB
from app.models.catalog import Category
from app.schemas.catalog import CategoryOut, ProductFilters, ProductOut
from app.schemas.common import Id, Page
from app.services.catalog import product_page, published_product, visible
from app.services.views import record_view

router = APIRouter(tags=["Витрина"])


@router.get("/categories", summary="Получить список категорий")
async def categories(db: DB) -> list[CategoryOut]:
    rows = await db.scalars(select(Category).order_by(Category.id))
    return [CategoryOut.model_validate(c) for c in rows]


@router.get("/products", summary="Найти товары на витрине", responses=INVALID_INPUT)
async def products(filters: Annotated[ProductFilters, Query()], db: DB) -> Page[ProductOut]:
    """Поиск `q` учитывает название и описание. Указывайте цены в копейках."""
    return await product_page(db, filters, visible(), ProductOut)


@router.get(
    "/products/{product_id}",
    summary="Открыть карточку товара (вход необязателен)",
    openapi_extra=OPTIONAL_AUTH,
    responses={**INVALID_TOKEN, **INVALID_INPUT, 404: problem("Товар недоступен на витрине")},
)
async def detail(product_id: Id, viewer: Viewer, db: DB, cache: Store) -> ProductOut:
    """После входа просмотр попадёт в историю `GET /api/v1/users/me/views`."""
    product = ProductOut.model_validate(await published_product(db, product_id))
    if viewer:
        await record_view(db, cache, viewer.user.id, product.id)
    return product
