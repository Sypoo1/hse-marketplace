import asyncio

import pytest

from tests.accounts import new_seller, new_user
from tests.cart import add
from tests.checkout import checkout_request
from tests.products import create_product


async def test_two_sellers_and_retries(client, seller, admin, buyer, point):
    other = await new_seller(client, admin, "another")
    a = await create_product(client, seller, stock=4, price=1200)
    b = await create_product(client, other, price=2400)
    await add(client, buyer, a["id"], 2)
    await add(client, buyer, b["id"])
    req = await checkout_request(client, buyer, point)
    first, second = await asyncio.gather(
        client.post("orders", **req), client.post("orders", **req)
    )
    assert first.status_code == second.status_code == 201
    order = first.json()
    assert second.json() == order
    assert order["paid_at"] and order["pickup_point"]["id"] == point
    assert order["total"] == 4800
    assert [p["total"] for p in order["parts"]] == [2400, 2400]
    assert [p["seller"] for p in order["parts"]] == [a["seller"], b["seller"]]
    assert (await client.get("cart", headers=buyer)).json()["items"] == []
    url = f"orders/{order['id']}"
    assert (await client.get(url, headers=seller)).status_code == 404
    assert (await client.get("orders", headers=seller)).json() == []
    assert (await client.get("orders", headers=buyer)).json() == [order]
    assert (await client.get(f"products/{a['id']}")).json()["stock"] == 2
    req["json"]["recipient"] = "Другой человек"
    assert (await client.post("orders", **req)).status_code == 409
    await client.patch(
        f"seller/products/{a['id']}", headers=seller, json={"price": 9900, "name": "X"}
    )
    await client.delete(f"seller/products/{b['id']}", headers=other)
    assert (await client.get(url, headers=buyer)).json() == order


@pytest.mark.parametrize("changes", [{"price": 321}, {"stock": 0}, {"is_published": False}])
async def test_checkout_conflict_preserves_all(client, seller, admin, buyer, point, changes):
    other = await new_seller(client, admin, "second")
    a = await create_product(client, seller, stock=1)
    b = await create_product(client, other, stock=1)
    await add(client, buyer, a["id"])
    await add(client, buyer, b["id"])
    req = await checkout_request(client, buyer, point)
    edited = await client.patch(f"seller/products/{b['id']}", headers=other, json=changes)
    assert edited.status_code == 200
    res = await client.post("orders", **req)
    assert res.status_code == 409
    current = (await client.get("cart", headers=buyer)).json()
    assert current == res.json()["detail"]["cart"]
    assert current["total_quantity"] == 2
    assert (await client.get(f"products/{a['id']}")).json()["stock"] == 1
    assert (await client.get("orders", headers=buyer)).json() == []
    if "price" in changes:
        retry = await client.post("orders", **await checkout_request(client, buyer, point))
        assert retry.json()["total"] == a["price"] + 321


async def test_hidden_item_blocks_new_sales_only(client, admin, seller, buyer, point):
    item = await create_product(client, seller, stock=3)
    await add(client, buyer, item["id"])
    req = await checkout_request(client, buyer, point)
    order = (await client.post("orders", **req)).json()
    await add(client, buyer, item["id"])
    attempt = await checkout_request(client, buyer, point)
    path = f"products/{item['id']}"
    hidden = await client.patch(f"admin/{path}", json={"is_hidden": True}, headers=admin)
    assert hidden.status_code == 200 and not hidden.json()["available"]

    conflict = await client.post("orders", **attempt)
    assert conflict.status_code == 409
    line = conflict.json()["detail"]["cart"]["items"][0]
    assert line["product"] is None and line["issue"]
    assert (await client.get("orders", headers=buyer)).json() == [order]
    assert (await client.post("orders", **req)).json() == order
    assert (await client.get(f"seller/{path}", headers=seller)).json()["stock"] == 2

    part = order["parts"][0]
    for status in ("ready", "received"):
        res = await client.patch(
            f"seller/orders/{part['id']}", headers=seller, json={"status": status}
        )
        assert res.status_code == 200
    updated = (await client.get(f"orders/{order['id']}", headers=buyer)).json()
    assert updated["parts"][0]["status"] == "received"
    assert updated["parts"][0]["items"] == part["items"]


async def test_last_unit(client, seller, buyer, point):
    another = await new_user(client)
    p = await create_product(client, seller, stock=1)
    reqs = []
    for user in (buyer, another):
        await add(client, user, p["id"])
        reqs.append(await checkout_request(client, user, point))
    results = await asyncio.gather(*(client.post("orders", **req) for req in reqs))
    assert sorted(r.status_code for r in results) == [201, 409]
    for user, res in zip((buyer, another), results, strict=True):
        remaining = (await client.get("cart", headers=user)).json()
        assert remaining["total_quantity"] == (0 if res.is_success else 1)
    assert (await client.get(f"products/{p['id']}")).json()["stock"] == 0


async def test_concurrent_checkout_with_insufficient_stock(client, seller, point):
    p = await create_product(client, seller, stock=3)
    requests = []
    for _ in range(10):
        user = await new_user(client)
        await add(client, user, p["id"])
        requests.append(await checkout_request(client, user, point))
    results = await asyncio.gather(*(client.post("orders", **r) for r in requests))
    assert sorted(result.status_code for result in results) == [201] * 3 + [409] * 7
    for request, result in zip(requests, results, strict=True):
        headers = request["headers"]
        orders = (await client.get("orders", headers=headers)).json()
        cart = (await client.get("cart", headers=headers)).json()
        if result.is_success:
            assert orders == [result.json()]
            assert cart["total_quantity"] == 0
            assert (await client.post("orders", **request)).json() == result.json()
        else:
            assert orders == []
            assert cart["total_quantity"] == 1
            assert not cart["checkout_ready"]
    assert (await client.get(f"products/{p['id']}")).json()["stock"] == 0


async def test_empty_invalid_or_stale(client, seller, buyer, point):
    req = await checkout_request(client, buyer, point)
    assert (await client.post("orders", **req)).status_code == 409
    p = await create_product(client, seller)
    await add(client, buyer, p["id"])
    assert (await client.post("orders", **req)).status_code == 409
    req = await checkout_request(client, buyer, point)
    assert (await client.post("orders", json=req["json"], headers=buyer)).status_code == 422
    req["json"]["pickup_point_id"] = 999
    assert (await client.post("orders", **req)).status_code == 422
    assert (await client.get("orders", headers=buyer)).json() == []
