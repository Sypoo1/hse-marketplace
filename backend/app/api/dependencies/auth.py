from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.core.config import Settings
from app.db.session import DB
from app.models.accounts import RefreshToken, Seller, User
from app.services.auth import session_id, unauthorized


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


Config = Annotated[Settings, Depends(get_settings)]
bearer_scheme = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    description=(
        "Вставьте значение `access_token` из ответа `POST /api/v1/auth/login` "
        "без кавычек и префикса `Bearer`. Swagger UI добавит его сам."
    ),
)
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


@dataclass(frozen=True)
class Account:
    user: User
    seller: Seller | None
    session_id: UUID


async def get_optional_account(db: DB, config: Config, bearer: Bearer) -> Account | None:
    if bearer is None:
        return None
    sid = session_id(bearer.credentials, config)
    result = await db.execute(
        select(User, Seller)
        .join(RefreshToken, RefreshToken.user_id == User.id)
        .outerjoin(Seller, Seller.owner_id == User.id)
        .where(RefreshToken.id == sid, RefreshToken.expires_at > datetime.now(UTC))
    )
    row = result.one_or_none()
    if row is None:
        raise unauthorized()
    return Account(row[0], row[1], sid)


Viewer = Annotated[Account | None, Depends(get_optional_account)]


async def require_account(viewer: Viewer) -> Account:
    if viewer is None:
        raise unauthorized()
    return viewer


Current = Annotated[Account, Depends(require_account)]


async def require_seller(account: Current) -> Seller:
    if account.seller is None:
        raise HTTPException(403, "Требуются права продавца")
    return account.seller


async def require_admin(account: Current) -> User:
    if not account.user.is_admin:
        raise HTTPException(403, "Требуются права администратора")
    return account.user


Shop = Annotated[Seller, Depends(require_seller)]
Admin = Annotated[User, Depends(require_admin)]
