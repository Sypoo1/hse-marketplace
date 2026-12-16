from fastapi import APIRouter, Depends
from sqlalchemy import delete
from starlette.concurrency import run_in_threadpool

from app.api.dependencies.auth import Config, Current
from app.api.dependencies.browser import Browser, forget_cookie
from app.api.dependencies.cache import Store
from app.api.openapi import AUTH_REQUIRED, INVALID_INPUT, Responses, problem, token_error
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
from app.schemas.errors import ApiProblem
from app.services import auth

router = APIRouter(tags=["Аккаунт"])

LOGIN_ERRORS: Responses = {
    401: problem(
        "Проверьте логин и пароль", example=ApiProblem(detail="Неверный логин или пароль")
    ),
    422: problem(
        "Исправьте поля из списка `fields`",
        example=ApiProblem(detail="Проверьте введённые данные", fields=["login", "password"]),
    ),
    429: {
        **problem("Слишком много попыток входа. Повторите через указанное число секунд"),
        "headers": {
            "Retry-After": {
                "description": "Сколько секунд ждать до следующей попытки",
                "schema": {"type": "integer", "minimum": 1},
            }
        },
    },
    503: problem("Вход временно недоступен. Повторите позже"),
}
REFRESH_ERRORS: Responses = {
    **INVALID_INPUT,
    401: token_error("Токен обновления отсутствует, недействителен или уже использован"),
}
BROWSER_ERRORS: Responses = {403: problem("Адрес страницы в Origin не совпадает с адресом API")}


def profile(user: User, seller: SellerOut | None = None) -> Profile:
    return Profile(
        id=user.id,
        login=user.login,
        first_name=user.first_name,
        last_name=user.last_name,
        is_admin=user.is_admin,
        seller=seller,
    )


@router.post(
    "/auth/register",
    status_code=201,
    summary="Создать аккаунт покупателя",
    responses={**INVALID_INPUT, 409: problem("Этот логин уже занят")},
)
async def register(data: Register, db: DB) -> Profile:
    """После регистрации войдите через `POST /api/v1/auth/login`, чтобы получить токены."""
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


@router.post("/auth/login", summary="Войти через Swagger UI или API", responses=LOGIN_ERRORS)
async def login(data: Credentials, db: DB, config: Config, cache: Store) -> Tokens:
    """Скопируйте `access_token` в **Authorize** без кавычек и префикса `Bearer`.
    Сохраните `refresh_token` для однократного обмена через `POST /api/v1/auth/refresh`.
    """
    return await auth.authenticate(db, data, config, cache)


@router.post(
    "/auth/browser/login",
    summary="Войти на витрину",
    responses={**LOGIN_ERRORS, **BROWSER_ERRORS},
)
async def browser_login(
    browser: Browser,
    data: Credentials,
    db: DB,
    cache: Store,
) -> AccessToken:
    """Витрина получает `access_token` в ответе, а токен обновления — в HttpOnly cookie.
    Для входа в Swagger UI удобнее использовать `POST /api/v1/auth/login`.
    """
    pair = await auth.authenticate(db, data, browser.settings, cache)
    return browser.grant(pair)


@router.post(
    "/auth/browser/refresh",
    summary="Обновить сеанс витрины",
    responses={**REFRESH_ERRORS, **BROWSER_ERRORS},
)
async def browser_refresh(browser: Browser, db: DB) -> AccessToken:
    """Браузер отправит cookie сам. Укажите тот же `X-Polka-Tab`, что и при входе на витрину."""
    secret = browser.refresh_token
    if not secret:
        raise auth.unauthorized()
    pair = await auth.rotate(db, secret, browser.settings)
    return browser.grant(pair)


@router.post("/auth/refresh", summary="Обновить пару токенов", responses=REFRESH_ERRORS)
async def refresh(data: Refresh, db: DB, config: Config) -> Tokens:
    """Передайте последний `refresh_token`. После обмена он перестанет действовать.
    В Swagger UI нажмите **Authorize** → **Logout** и укажите новый `access_token`.
    """
    return await auth.rotate(db, data.refresh_token.get_secret_value(), config)


@router.post(
    "/auth/logout",
    status_code=204,
    dependencies=[Depends(forget_cookie)],
    summary="Завершить текущий сеанс",
    responses={**AUTH_REQUIRED, **INVALID_INPUT},
)
async def logout(account: Current, db: DB) -> None:
    """После ответа `204` удалите токен из Swagger UI через **Authorize** → **Logout**."""
    await db.execute(delete(RefreshToken).where(RefreshToken.id == account.session_id))
    await db.commit()


@router.post(
    "/auth/change-password",
    status_code=204,
    dependencies=[Depends(forget_cookie)],
    summary="Сменить пароль и завершить все сеансы",
    responses={**AUTH_REQUIRED, **INVALID_INPUT, 400: problem("Текущий пароль неверен")},
)
async def change_password(data: ChangePassword, account: Current, db: DB) -> None:
    """После смены пароля войдите заново на всех устройствах."""
    await auth.change_password(db, account.user.id, data)


@router.get("/users/me", summary="Посмотреть свой профиль и права", responses=AUTH_REQUIRED)
async def me(account: Current) -> Profile:
    """У продавца в `seller` указан магазин. У администратора `is_admin` равно `true`."""
    seller = SellerOut.model_validate(account.seller) if account.seller else None
    return profile(account.user, seller)
