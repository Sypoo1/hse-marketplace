from fastapi import APIRouter, Request, Response
from sqlalchemy import delete
from starlette.concurrency import run_in_threadpool

from app.api.dependencies.auth import Config, Current
from app.api.dependencies.browser import BrowserCookie, Tab, browser_access, forget_cookie
from app.db.session import DB
from app.models.accounts import RefreshToken, User
from app.schemas.auth import (
    AccessToken,
    ChangePassword,
    Credentials,
    Profile,
    Refresh,
    Register,
    SellerOut,
    Tokens,
)
from app.services import auth

router = APIRouter(tags=["Аккаунт"])


def profile(user: User, seller: SellerOut | None = None) -> Profile:
    return Profile(
        id=user.id,
        login=user.login,
        first_name=user.first_name,
        last_name=user.last_name,
        is_admin=user.is_admin,
        seller=seller,
    )


@router.post("/auth/register", status_code=201)
async def register(data: Register, db: DB) -> Profile:
    """Создать аккаунт покупателя."""
    user = User(
        login=data.login,
        first_name=data.first_name,
        last_name=data.last_name,
        password_hash=await run_in_threadpool(
            auth.hasher.hash, data.password.get_secret_value()
        ),
    )
    db.add(user)
    await db.commit()
    return profile(user)


@router.post("/auth/login")
async def login(data: Credentials, db: DB, config: Config) -> Tokens:
    """Вход для API-клиентов. Интерфейс магазина использует /auth/browser/login."""
    return await auth.authenticate(db, data, config)


@router.post("/auth/browser/login")
async def browser_login(
    request: Request,
    response: Response,
    cookie: BrowserCookie,
    data: Credentials,
    db: DB,
    config: Config,
) -> AccessToken:
    """Доступ для вкладки. Одноразовый токен обновления доступен только через HttpOnly."""
    pair = await auth.authenticate(db, data, config)
    return browser_access(request, response, cookie, pair)


@router.post("/auth/browser/refresh")
async def browser_refresh(
    request: Request, response: Response, cookie: BrowserCookie, db: DB, config: Config
) -> AccessToken:
    """Обновить токены только для текущей вкладки."""
    secret = request.cookies.get(cookie)
    if not secret:
        raise auth.unauthorized()
    pair = await auth.rotate(db, secret, config)
    return browser_access(request, response, cookie, pair)


@router.post("/auth/refresh")
async def refresh(data: Refresh, db: DB, config: Config) -> Tokens:
    """Обменять одноразовый токен на новую пару токенов."""
    return await auth.rotate(db, data.refresh_token.get_secret_value(), config)


@router.post("/auth/logout", status_code=204)
async def logout(account: Current, db: DB, response: Response, tab: Tab = None) -> None:
    await db.execute(delete(RefreshToken).where(RefreshToken.id == account.session_id))
    await db.commit()
    forget_cookie(response, tab)


@router.post("/auth/change-password", status_code=204)
async def change_password(
    data: ChangePassword, account: Current, db: DB, response: Response, tab: Tab = None
) -> None:
    """Сменить пароль и завершить все сеансы пользователя."""
    await auth.change_password(db, account.user.id, data)
    forget_cookie(response, tab)


@router.get("/users/me")
async def me(account: Current) -> Profile:
    seller = SellerOut.model_validate(account.seller) if account.seller else None
    return profile(account.user, seller)
