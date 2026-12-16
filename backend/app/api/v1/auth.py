from fastapi import APIRouter, Depends
from sqlalchemy import delete
from starlette.concurrency import run_in_threadpool

from app.api.dependencies.auth import Config, Current
from app.api.dependencies.browser import Browser, forget_cookie
from app.api.dependencies.cache import Store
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
async def login(data: Credentials, db: DB, config: Config, cache: Store) -> Tokens:
    """Вход для API-клиентов. Интерфейс магазина использует /auth/browser/login."""
    return await auth.authenticate(db, data, config, cache)


@router.post("/auth/browser/login")
async def browser_login(
    browser: Browser,
    data: Credentials,
    db: DB,
    cache: Store,
) -> AccessToken:
    """Войти в браузере. Токен обновления сохраняется в HttpOnly cookie."""
    pair = await auth.authenticate(db, data, browser.settings, cache)
    return browser.grant(pair)


@router.post("/auth/browser/refresh")
async def browser_refresh(browser: Browser, db: DB) -> AccessToken:
    """Обновить общую сессию браузера и выдать токен доступа странице."""
    secret = browser.refresh_token
    if not secret:
        raise auth.unauthorized()
    pair = await auth.rotate(db, secret, browser.settings)
    return browser.grant(pair)


@router.post("/auth/refresh")
async def refresh(data: Refresh, db: DB, config: Config) -> Tokens:
    """Обменять одноразовый токен на новую пару токенов."""
    return await auth.rotate(db, data.refresh_token.get_secret_value(), config)


@router.post("/auth/logout", status_code=204, dependencies=[Depends(forget_cookie)])
async def logout(account: Current, db: DB) -> None:
    await db.execute(delete(RefreshToken).where(RefreshToken.id == account.session_id))
    await db.commit()


@router.post("/auth/change-password", status_code=204, dependencies=[Depends(forget_cookie)])
async def change_password(data: ChangePassword, account: Current, db: DB) -> None:
    """Сменить пароль и завершить все сеансы пользователя."""
    await auth.change_password(db, account.user.id, data)


@router.get("/users/me")
async def me(account: Current) -> Profile:
    seller = SellerOut.model_validate(account.seller) if account.seller else None
    return profile(account.user, seller)
