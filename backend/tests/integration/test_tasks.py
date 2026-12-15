from app.services.popularity import COUNTS, KEY
from app.tasks.popularity import refresh
from tests.products import create_product


async def test_refresh_is_repeatable(client, settings, app, seller, buyer, admin):
    p = await create_product(client, seller)
    another = await create_product(client, seller)
    await client.get(f"products/{p['id']}", headers=buyer)
    await client.get(f"products/{p['id']}", headers=admin)
    await client.get(f"products/{another['id']}", headers=buyer)
    key = f"{settings.redis_prefix}:{KEY}"
    for _ in range(2):
        assert await refresh(settings) == 2
        assert COUNTS.validate_json(await app.state.redis.get(key)) == {
            p["id"]: 2,
            another["id"]: 1,
        }
        assert 0 < await app.state.redis.ttl(key) <= 180
    assert (await client.get("recommendations")).json()[0]["id"] == p["id"]
    await client.delete(f"seller/products/{p['id']}", headers=seller)
    assert (await client.get("recommendations")).json()[0]["id"] == another["id"]


async def test_cache_hit_expiry_and_recovery(client, settings, app, seller, buyer):
    popular = await create_product(client, seller)
    cached = await create_product(client, seller)
    await client.get(f"products/{popular['id']}", headers=buyer)
    cache = app.state.redis
    key = f"{settings.redis_prefix}:{KEY}"

    async def top_id():
        response = await client.get("recommendations?limit=1")
        assert response.status_code == 200
        return response.json()[0]["id"]

    assert await top_id() == popular["id"]
    await cache.set(key, COUNTS.dump_json({cached["id"]: 5}), ex=60)
    assert await top_id() == cached["id"]
    await cache.expire(key, 0)
    assert await top_id() == popular["id"]
    for invalid in [b"\xff", "incomplete", '{"1": -3}', '{"2": true}', '{"0": 2}']:
        await cache.set(key, invalid, ex=60)
        assert await top_id() == popular["id"]
    assert await refresh(settings) == 1
    assert COUNTS.validate_json(await cache.get(key)) == {popular["id"]: 1}
