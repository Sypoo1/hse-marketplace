from unittest.mock import AsyncMock

from redis.exceptions import RedisError

from tests.cart import add
from tests.checkout import purchase
from tests.products import create_product


async def test_order_visibility_and_broker_failure(
    client, app, admin, buyer, seller, point, monkeypatch
):
    item = await create_product(client, seller)
    await add(client, buyer, item["id"])
    order = await purchase(client, buyer, point)
    url = f"orders/{order['id']}/events"
    assert (await client.get(url, headers=admin)).status_code == 404
    assert (await client.get(url)).status_code == 401
    monkeypatch.setattr(app.state.redis, "publish", AsyncMock(side_effect=RedisError()))
    part = order["parts"][0]["id"]
    result = await client.patch(
        f"seller/orders/{part}", headers=seller, json={"status": "ready"}
    )
    assert result.status_code == 200
    updated = await client.get(f"orders/{order['id']}", headers=buyer)
    assert updated.json()["parts"][0]["status"] == "ready"
