from uuid import uuid4

import pytest


@pytest.fixture
async def point(client, admin):
    created = await client.post(
        "admin/pickup-points",
        headers=admin,
        json={"name": "Парк", "address": "Тестовый бульвар, 1"},
    )
    return created.json()["id"]


async def checkout_request(client, user, point):
    cart = (await client.get("cart", headers=user)).json()
    return {
        "headers": user | {"Idempotency-Key": str(uuid4())},
        "json": {
            "cart_version": cart["cart_version"],
            "recipient": "Тестовый покупатель",
            "pickup_point_id": point,
        },
    }


async def purchase(client, user, point):
    res = await client.post("orders", **await checkout_request(client, user, point))
    assert res.status_code == 201, res.text
    return res.json()
