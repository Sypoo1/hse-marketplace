from fastapi import APIRouter

from app.api.openapi import problem
from app.api.v1 import (
    auth,
    cart,
    catalog,
    orders,
    pickup,
    promotions,
    recommendations,
    reviews,
    views,
)
from app.api.v1.admin import moderation, purchases, sellers
from app.api.v1.seller import products, sales

router = APIRouter(
    prefix="/api/v1",
    responses={"4XX": problem("Другие ошибки запроса или доступа")},
)
router.include_router(auth.router)
router.include_router(recommendations.router)
router.include_router(views.router)
router.include_router(promotions.router)
router.include_router(reviews.router)
router.include_router(purchases.router)
router.include_router(sales.router)
router.include_router(orders.router)
router.include_router(cart.router)
router.include_router(pickup.router)
router.include_router(catalog.router)
router.include_router(moderation.router)
router.include_router(products.router)
router.include_router(sellers.router)
