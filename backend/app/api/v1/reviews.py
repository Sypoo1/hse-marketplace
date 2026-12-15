from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import Current, Viewer
from app.db.session import DB
from app.models.accounts import User
from app.models.catalog import Review
from app.schemas.common import Id
from app.schemas.reviews import ReviewCreate, ReviewEdit, ReviewOut, Reviews
from app.services.catalog import published_product
from app.services.reviews import can_review, to_review, verify_purchase

router = APIRouter(prefix="/products/{product_id}/reviews", tags=["Отзывы"])


@router.get("")
async def list_reviews(product_id: Id, viewer: Viewer, db: DB) -> Reviews:
    product = await published_product(db, product_id)
    rows = await db.execute(
        select(Review, User.first_name)
        .join(User, User.id == Review.user_id)
        .where(Review.product_id == product_id)
        .order_by(Review.id.desc())
    )
    items = []
    own = None
    for review, name in rows:
        items.append(to_review(review, name))
        if viewer and review.user_id == viewer.user.id:
            own = review.id
    eligible = viewer is not None and await can_review(db, viewer.user.id, product)
    return Reviews(items=items, eligible=eligible, my_review_id=own)


@router.post("", status_code=201)
async def write_review(
    product_id: Id, data: ReviewCreate, account: Current, db: DB
) -> ReviewOut:
    product = await published_product(db, product_id)
    await verify_purchase(db, account.user.id, product)
    # Уникальный индекс закрывает в том числе две одновременные отправки.
    review = Review(product_id=product.id, user_id=account.user.id, **data.model_dump())
    db.add(review)
    await db.commit()
    return to_review(review, account.user.first_name)


@router.patch("/me")
async def edit_review(product_id: Id, data: ReviewEdit, account: Current, db: DB) -> ReviewOut:
    product = await published_product(db, product_id)
    await verify_purchase(db, account.user.id, product)
    review = await db.scalar(
        select(Review)
        .where(Review.product_id == product.id, Review.user_id == account.user.id)
        .with_for_update()
    )
    if not review:
        raise HTTPException(404, "Вы ещё не оставляли отзыв")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    await db.commit()
    return to_review(review, account.user.first_name)
