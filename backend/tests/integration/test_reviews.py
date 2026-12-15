from tests.accounts import new_seller, new_user
from tests.cart import add
from tests.checkout import purchase
from tests.products import create_product


async def receive(client, seller, part):
    for status in ("ready", "received"):
        res = await client.patch(
            f"seller/orders/{part['id']}", headers=seller, json={"status": status}
        )
        assert res.status_code == 200


async def test_reviews_after_receipt(client, admin, seller, buyer, point):
    second = await new_seller(client, admin, "second")
    a = await create_product(client, seller)
    b = await create_product(client, second)
    url = f"products/{a['id']}/reviews"
    data = {"stars": 5, "text": "Понравилось"}
    assert (await client.post(url, headers=buyer, json=data)).status_code == 403
    for p in (a, b):
        await add(client, buyer, p["id"])
    order = await purchase(client, buyer, point)
    assert (await client.post(url, headers=buyer, json=data)).status_code == 403
    await receive(client, seller, order["parts"][0])
    assert (await client.get(url, headers=buyer)).json()["eligible"]
    assert (await client.patch(url + "/me", headers=buyer, json=data)).status_code == 404
    assert (
        await client.post(f"products/{b['id']}/reviews", headers=buyer, json=data)
    ).status_code == 403
    for changes in ({"stars": 0}, {"stars": 6}, {"stars": True}, {"text": " "}):
        assert (await client.post(url, headers=buyer, json=data | changes)).status_code == 422
    created = await client.post(url, headers=buyer, json=data)
    assert created.status_code == 201
    assert (await client.post(url, headers=buyer, json=data)).status_code == 409
    updated = await client.patch(url + "/me", headers=buyer, json={"stars": 4})
    assert updated.json()["text"] == data["text"]
    assert (await client.get(url, headers=buyer)).json()["my_review_id"] == created.json()["id"]
    guest = (await client.get(url)).json()
    assert guest == {"eligible": False, "my_review_id": None, "items": [updated.json()]}
    other = await new_user(client)
    assert (await client.patch(url + "/me", headers=other, json=data)).status_code == 403
    assert (await client.get(f"products/{a['id']}")).json()["rating"] == 4
    assert (await client.get(f"products/{b['id']}")).json()["rating"] == 0
    assert (await client.get("products?min_rating=4")).json()["total"] == 1
    assert (await client.get("products?min_rating=4.5")).json()["total"] == 0


async def test_seller_cannot_review_own_purchase(client, seller, point):
    product = await create_product(client, seller)
    await add(client, seller, product["id"])
    order = await purchase(client, seller, point)
    await receive(client, seller, order["parts"][0])
    data = {"stars": 5, "text": "Самый лучший"}
    url = f"products/{product['id']}/reviews"
    assert (await client.post(url, headers=seller, json=data)).status_code == 403
    assert (await client.patch(url + "/me", headers=seller, json=data)).status_code == 403
