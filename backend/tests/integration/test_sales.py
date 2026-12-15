import asyncio

from tests.accounts import new_seller
from tests.cart import add
from tests.checkout import purchase
from tests.products import create_product


async def test_separate_deliveries(client, admin, seller, buyer, point):
    other = await new_seller(client, admin, "second")
    for shop, price in [(seller, 130), (other, 470)]:
        p = await create_product(client, shop, price=price)
        await add(client, buyer, p["id"])
    order = await purchase(client, buyer, point)
    assert (await client.get("admin/orders", headers=admin)).json() == [order]
    assert (await client.get("admin/orders", headers=seller)).status_code == 403
    assert (await client.get("seller/orders", headers=buyer)).status_code == 403
    for i, shop in enumerate((seller, other)):
        sales = (await client.get("seller/orders", headers=shop)).json()
        assert len(sales) == 1 and sales[0]["part"] == order["parts"][i]
        assert sales[0]["pickup_point"]["id"] == point
        assert sales[0]["part"]["total"] in [130, 470]
    url = f"seller/orders/{order['parts'][0]['id']}"
    assert (await client.patch(url, json={"status": "ready"}, headers=other)).status_code == 404
    for status, expected in [
        ("received", 409),
        ("unknown", 422),
        ("ready", 200),
        ("new", 409),
        ("received", 200),
        ("ready", 409),
    ]:
        result = await client.patch(url, headers=seller, json={"status": status})
        assert result.status_code == expected
    updated = (await client.get("orders", headers=buyer)).json()[0]
    assert [part["status"] for part in updated["parts"]] == ["received", "new"]
    assert updated["paid_at"] == order["paid_at"]
    assert (await client.get("admin/orders", headers=admin)).json() == [updated]


async def test_concurrent_transition(client, buyer, seller, point):
    item = await create_product(client, seller)
    await add(client, buyer, item["id"])
    order = await purchase(client, buyer, point)
    url = f"seller/orders/{order['parts'][0]['id']}"
    results = await asyncio.gather(
        *(client.patch(url, headers=seller, json={"status": "ready"}) for _ in range(2))
    )
    assert sorted(result.status_code for result in results) == [200, 409]
    detail = await client.get(f"orders/{order['id']}", headers=buyer)
    assert detail.json()["parts"][0]["status"] == "ready"
