"""Общий лимит входов через API и браузер без записи логина в Redis."""

import logging
from hmac import digest

from fastapi import HTTPException
from redis.exceptions import RedisError

from app.core.config import Settings
from app.db.cache import Cache

MAX_ATTEMPTS = 5
WINDOW = 60
log = logging.getLogger(__name__)


async def check_attempt(cache: Cache, settings: Settings, login: str) -> str:
    secret = settings.jwt_secret.get_secret_value().encode()
    fingerprint = digest(secret, login.encode(), "sha256").hex()
    key = cache.key(f"login:{fingerprint}")
    try:
        # Учитываем и параллельные запросы. Повтор не продлевает окно блокировки.
        async with cache.client.pipeline(transaction=True) as batch:
            batch.incr(key)
            batch.expire(key, WINDOW, nx=True)
            batch.ttl(key)
            attempts, _, ttl = await batch.execute()
    except RedisError:
        log.warning("Счётчик входов недоступен")
        raise HTTPException(503, "Вход временно недоступен. Повторите позже") from None
    if attempts > MAX_ATTEMPTS:
        raise HTTPException(
            429,
            "Слишком много попыток входа. Попробуйте через минуту",
            headers={"Retry-After": str(max(1, ttl))},
        )
    return key


async def reset_attempts(cache: Cache, key: str) -> None:
    try:
        await cache.client.delete(key)
    except RedisError:
        # Вход уже подтверждён, а ключ в любом случае истечёт через минуту.
        log.warning("Не удалось сбросить счётчик входов")
