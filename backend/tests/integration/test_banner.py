from tests.products import create_product


async def test_banner_lifecycle(client, admin, seller):
    path = "admin/promotions/banner"
    assert (await client.get(path, headers=admin)).json() is None
    assert (await client.get(path, headers=seller)).status_code == 403
    assert (await client.get("promotions")).json() == []
    product = await create_product(client, seller)
    values = {"title": "Товар недели", "product_id": product["id"], "is_active": True}
    assert (await client.put(path, headers=seller, json=values)).status_code == 403
    assert (await client.put(path, headers=admin, json=values)).json() == values
    assert (await client.get(path, headers=admin)).json() == values
    shown = (await client.get("promotions")).json()
    assert len(shown) == 1 and shown[0]["product"]["price"] == product["price"]
    assert shown[0]["title"] == values["title"]
    for enabled in [False, True]:
        res = await client.put(path, headers=admin, json=values | {"is_active": enabled})
        assert res.status_code == 200
        assert bool((await client.get("promotions")).json()) == enabled
    await client.patch(f"seller/products/{product['id']}", headers=seller, json={"stock": 0})
    assert (await client.get("promotions")).json() == []
    assert (await client.put(path, headers=admin, json=values)).status_code == 409
    await client.delete(f"seller/products/{product['id']}", headers=seller)
    assert (await client.put(path, headers=admin, json=values)).status_code == 404
