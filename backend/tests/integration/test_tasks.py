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
