from fastapi import APIRouter

from app.api.v1 import auth
from app.api.v1.admin import sellers
from app.api.v1.seller import products

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(products.router)
router.include_router(sellers.router)
