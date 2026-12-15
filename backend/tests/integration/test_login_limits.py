from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from redis.exceptions import RedisError
from sqlalchemy import select

from app.models.accounts import RefreshToken
from app.services.login_attempts import MAX_ATTEMPTS, WINDOW
from tests.accounts import PASSWORD, login_pair, register


async def test_invalid_login_creates_no_session(client, app):
    await register(client, "shopper")
    tab = {"X-Polka-Tab": str(uuid4())}
    for login in ("shopper", "absent"):
        res = await client.post(
            "auth/browser/login",
            headers=tab,
            json={"login": login, "password": "unrelated-password"},
        )
        assert res.status_code == 401
        assert res.json() == {"detail": "Неверный логин или пароль"}
        assert "set-cookie" not in res.headers
    assert (await client.post("auth/browser/refresh", headers=tab)).status_code == 401
    async with app.state.sessions() as db:
        assert await db.scalar(select(RefreshToken.id)) is None


async def test_login_limit_shared_between_clients(client, app, settings):
    await register(client, "shopper")
    cache = app.state.redis
    data = {"login": " SHOPPER ", "password": "unrelated-password"}
    assert (await client.post("auth/login", json=data)).status_code == 401
    (key,) = await cache.keys(f"{settings.redis_prefix}:login:*")
    assert "shopper" not in key
    assert 0 < await cache.ttl(key) <= WINDOW
    # Ставим счётчик на границу окна без серии тяжёлых проверок пароля.
    await cache.set(key, MAX_ATTEMPTS - 1, ex=30)
    tab = {"X-Polka-Tab": str(uuid4())}
    denied = await client.post("auth/browser/login", headers=tab, json=data)
    assert denied.status_code == 401
    creds = {"login": "shopper", "password": PASSWORD}
    blocked = await client.post("auth/login", json=creds)
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["retry-after"]) <= 30
    assert "set-cookie" not in blocked.headers
    await register(client, "another")
    await login_pair(client, "another")
    await cache.expire(key, 0)
    assert (await client.post("auth/login", json=data)).status_code == 401
    await login_pair(client, "shopper")
    assert not await cache.exists(key)


async def test_login_without_counter(client, app, monkeypatch):
    await register(client, "user")
    data = {"login": "user", "password": PASSWORD}
    with monkeypatch.context() as patch:
        patch.setattr(app.state.redis, "pipeline", Mock(side_effect=RedisError()))
        res = await client.post("auth/login", json=data)
        assert res.status_code == 503
    async with app.state.sessions() as db:
        assert await db.scalar(select(RefreshToken.id)) is None
    monkeypatch.setattr(app.state.redis, "delete", AsyncMock(side_effect=RedisError()))
    await login_pair(client, "user")
