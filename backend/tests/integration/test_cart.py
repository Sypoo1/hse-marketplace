import asyncio

from tests.accounts import new_seller
from tests.cart import add
from tests.products import create_product


async def test_cart_pages_and_totals(client, admin, seller, buyer):
    second = await new_seller(client, admin, "second")
    a = await create_product(client, seller, price=100)
    b = await create_product(client, second, category_id=2, price=200)
    assert (await client.get("cart/items")).status_code == 401
    assert (await client.get("cart")).status_code == 401
    for filters in [{"size": 101}, {"page": 0}, {"seller_id": -1}, {"category_id": 0}]:
        invalid = await client.get("cart/items", params=filters, headers=buyer)
        assert invalid.status_code == 422
    for quantity in [False, 0, 100, 1.1]:
        res = await client.post(
            "cart/items", headers=buyer, json={"product_id": a["id"], "quantity": quantity}
        )
        assert res.status_code == 422
    assert (await client.get("cart", headers=buyer)).json()["items"] == []
    first = await add(client, buyer, a["id"])
    doubled = await add(client, buyer, a["id"])
    assert doubled["cart_version"] != first["cart_version"]
    assert doubled["items"][0]["quantity"] == 2
    cart = await add(client, buyer, b["id"])
    assert cart["total_quantity"] == 3 and cart["cart_total"] == 400
    assert (await client.get("cart", headers=admin)).json()["total_quantity"] == 0
    for filters in [{"category_id": 2}, {"seller_id": b["seller"]["id"]}]:
        page = (await client.get("cart/items", params=filters, headers=buyer)).json()
        assert page["cart_version"] == cart["cart_version"] and page["cart_total"] == 400
        assert page["total"] == 1 and page["filtered_total"] == 200
        assert page["items"][0]["product_id"] == b["id"]
    page = (await client.get("cart/items?page=2&size=1", headers=buyer)).json()
    assert page["total"] == 2 and page["filtered_total"] == 400 and len(page["items"]) == 1
    assert (await client.get("cart/items?page=3&size=1", headers=buyer)).json()["items"] == []
    url = f"cart/items/{a['id']}"
    for qty, expected in [(3, 200), (0, 422), (100, 422), (1.2, 422), (6, 409)]:
        assert (
            await client.patch(url, json={"quantity": qty}, headers=buyer)
        ).status_code == expected
    summary = (await client.get("cart", headers=buyer)).json()
    assert summary["cart_total"] == 500 and summary["checkout_ready"]
    assert (await client.delete(url, headers=buyer)).status_code == 204
    assert (await client.get("cart", headers=buyer)).json()["cart_total"] == 200
    assert (await client.patch(url, json={"quantity": 1}, headers=buyer)).status_code == 404


async def test_concurrent_add_and_unavailable(client, seller, buyer, admin):
    p = await create_product(client, seller, stock=2)
    product = p["id"]
    await asyncio.gather(add(client, buyer, product), add(client, buyer, product))
    res = await client.post(
        "cart/items", headers=buyer, json={"product_id": product, "quantity": 1}
    )
    assert res.status_code == 409
    await client.patch(f"seller/products/{product}", headers=seller, json={"stock": 1})
    summary = (await client.get("cart", headers=buyer)).json()
    assert not summary["checkout_ready"] and summary["total_quantity"] == 2
    assert summary["items"][0]["issue"]
    await client.patch(f"admin/products/{product}", headers=admin, json={"is_hidden": True})
    blocked = (await client.get("cart", headers=buyer)).json()
    assert blocked["items"][0]["product"] is None
    assert (await client.delete(f"cart/items/{product}", headers=buyer)).status_code == 204
