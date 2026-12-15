"""В JWT хранится только идентификатор сессии. Права проверяем в БД на каждый запрос."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

import jwt
from fastapi import HTTPException
from pwdlib import PasswordHash
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.db.cache import Cache
from app.models.accounts import RefreshToken, User
from app.schemas.auth import ChangePassword, Credentials, Tokens
from app.services.login_attempts import check_attempt, reset_attempts

hasher = PasswordHash.recommended()
# Для отсутствующего логина выполняем такую же проверку Argon2.
_dummy_hash = hasher.hash(token_urlsafe())


def unauthorized() -> HTTPException:
    return HTTPException(
        401, "Войдите в аккаунт заново", headers={"WWW-Authenticate": "Bearer"}
    )


def session_id(token: str, settings: Settings) -> UUID:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized() from None


def digest(secret: str) -> str:
    return sha256(secret.encode()).hexdigest()


async def issue(db: AsyncSession, settings: Settings, session: RefreshToken) -> Tokens:
    now = datetime.now(UTC)
    secret = token_urlsafe(48)
    session.digest = digest(secret)
    session.expires_at = now + timedelta(days=settings.refresh_days)
    db.add(session)
    await db.flush()
    access = jwt.encode(
        {"sub": str(session.id), "exp": now + timedelta(minutes=settings.access_minutes)},
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    await db.commit()
    return Tokens(access_token=access, refresh_token=secret)


async def authenticate(
    db: AsyncSession, credentials: Credentials, settings: Settings, cache: Cache
) -> Tokens:
    key = await check_attempt(cache, settings, credentials.login)
    user = await db.scalar(
        select(User).where(User.login == credentials.login).with_for_update()
    )
    valid = await run_in_threadpool(
        hasher.verify,
        credentials.password.get_secret_value(),
        user.password_hash if user else _dummy_hash,
    )
    if user is None or not valid:
        raise HTTPException(401, "Неверный логин или пароль")
    await db.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user.id, RefreshToken.expires_at <= datetime.now(UTC)
        )
    )
    tokens = await issue(db, settings, RefreshToken(user_id=user.id))
    await reset_attempts(cache, key)
    return tokens


async def rotate(db: AsyncSession, secret: str, settings: Settings) -> Tokens:
    # Блокировка гарантирует, что один refresh-токен обменяют только один раз.
    session = await db.scalar(
        select(RefreshToken)
        .where(
            RefreshToken.digest == digest(secret),
            RefreshToken.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if session is None:
        raise unauthorized()
    return await issue(db, settings, session)


async def change_password(db: AsyncSession, user_id: int, data: ChangePassword) -> None:
    user = await db.get_one(User, user_id, with_for_update=True, populate_existing=True)
    if not await run_in_threadpool(
        hasher.verify, data.current_password.get_secret_value(), user.password_hash
    ):
        raise HTTPException(400, "Текущий пароль неверен")
    if data.current_password == data.new_password:
        raise HTTPException(422, "Придумайте новый пароль")
    user.password_hash = await run_in_threadpool(
        hasher.hash, data.new_password.get_secret_value()
    )
    await db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
    await db.commit()
