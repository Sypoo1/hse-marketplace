import asyncio
from uuid import uuid4

from tests.accounts import bearer, login_pair, new_user
from tests.cart import add
from tests.checkout import checkout_request
from tests.products import create_product


async def test_key_scoped_to_buyer_and_payload(client, seller, buyer, point):
    p = await create_product(client, seller, stock=5)
    other = await new_user(client)
    for user in [buyer, other]:
        await add(client, user, p["id"])
    request = await checkout_request(client, buyer, point)
    payload = request["json"]
    key = request["headers"]["Idempotency-Key"]
    orders = []
    for user in [buyer, other]:
        headers = user | {"Idempotency-Key": key}
        result = await client.post("orders", headers=headers, json=payload)
        assert result.status_code == 201
        orders.append(result.json()["id"])
        assert (await client.get("orders", headers=user)).json() == [result.json()]
    assert len(set(orders)) == 2
    for change in (
        {"recipient": "Другой получатель"},
        {"pickup_point_id": point + 1},
        {"cart_version": "0" * 64},
    ):
        res = await client.post("orders", headers=request["headers"], json=payload | change)
        assert res.status_code == 409
        assert isinstance(res.json()["detail"], str)
    assert (await client.get(f"products/{p['id']}")).json()["stock"] == 3


async def test_different_keys_cannot_buy_same_cart_twice(client, seller, buyer, point):
    p = await create_product(client, seller, stock=8)
    await add(client, buyer, p["id"], 2)
    payload = (await checkout_request(client, buyer, point))["json"]
    invalid = await client.post(
        "orders", headers=buyer | {"Idempotency-Key": "invalid"}, json=payload
    )
    assert invalid.status_code == 422
    results = await asyncio.gather(
        *(
            client.post(
                "orders", headers=buyer | {"Idempotency-Key": str(uuid4())}, json=payload
            )
            for _ in range(5)
        )
    )
    assert sorted(r.status_code for r in results) == [201, 409, 409, 409, 409]
    assert len((await client.get("orders", headers=buyer)).json()) == 1
    assert (await client.get(f"products/{p['id']}")).json()["stock"] == 6


async def test_repeated_cart_mutations(client, seller, buyer):
    p = await create_product(client, seller)
    await add(client, buyer, p["id"])
    url = f"cart/items/{p['id']}"
    for _ in range(2):
        response = await client.patch(url, headers=buyer, json={"quantity": 3})
        assert response.json()["total_quantity"] == 3
    for _ in range(2):
        assert (await client.delete(url, headers=buyer)).status_code == 204
    assert (await client.get("cart", headers=buyer)).json()["items"] == []


async def test_replay_after_logout_and_delivery_update(client, seller, buyer, point):
    item = await create_product(client, seller, stock=2)
    await add(client, buyer, item["id"])
    request = await checkout_request(client, buyer, point)
    order = (await client.post("orders", **request)).json()
    assert (await client.post("auth/logout", headers=buyer)).status_code == 204
    assert (await client.post("orders", **request)).status_code == 401

    url = f"seller/orders/{order['parts'][0]['id']}"
    assert (await client.patch(url, headers=seller, json={"status": "ready"})).is_success
    session = bearer(await login_pair(client, "buyer"))
    request["headers"].update(session)
    replay = await client.post("orders", **request)
    assert replay.status_code == 201
    assert replay.json()["id"] == order["id"]
    assert replay.json()["paid_at"] == order["paid_at"]
    assert replay.json()["parts"][0]["status"] == "ready"
    assert (await client.get("orders", headers=session)).json() == [replay.json()]
    assert (await client.get(f"products/{item['id']}")).json()["stock"] == 1
