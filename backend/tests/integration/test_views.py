from unittest.mock import AsyncMock

from redis.exceptions import RedisError

from tests.products import create_product


async def test_history_and_expiry(client, app, settings, seller, buyer, admin):
    user_id = (await client.get("users/me", headers=buyer)).json()["id"]
    product = (await create_product(client, seller))["id"]
    other = (await create_product(client, seller))["id"]
    url = f"products/{product}"
    assert (await client.get("users/me/views")).status_code == 401
    await client.get(url)
    assert (await client.get("users/me/views", headers=buyer)).json() == []
    for _ in range(2):
        await client.get(url, headers=buyer)
    await client.get(url, headers=admin)
    await client.get(f"products/{other}", headers=buyer)
    history = (await client.get("users/me/views", headers=buyer)).json()
    assert [v["product"]["id"] for v in history] == [other, product]
    assert history[1]["visits"] == 1
    key = f"{settings.redis_prefix}:view:{user_id}:{product}"
    assert 0 < await app.state.redis.ttl(key) <= 60
    await app.state.redis.expire(key, 0)
    await client.get(url, headers=buyer)
    updated = (await client.get("users/me/views", headers=buyer)).json()
    assert updated[0]["visits"] == 2
    assert len((await client.get("users/me/views", headers=admin)).json()) == 1
    await client.delete("seller/" + url, headers=seller)
    assert len((await client.get("users/me/views", headers=buyer)).json()) == 1


async def test_history_without_redis(client, app, seller, buyer, monkeypatch):
    monkeypatch.setattr(app.state.redis, "set", AsyncMock(side_effect=RedisError()))
    p = await create_product(client, seller)
    res = await client.get(f"products/{p['id']}", headers=buyer)
    assert res.status_code == 200
    assert len((await client.get("users/me/views", headers=buyer)).json()) == 1
