from tests.cart import add
from tests.checkout import checkout_request
from tests.products import create_product, product_data


async def test_json_types_do_not_change_catalog(client, seller, admin):
    for fields in ({"category_id": True}, {"is_published": 1}):
        created = await client.post(
            "seller/products", headers=seller, json=product_data(**fields)
        )
        assert created.status_code == 422
    p = await create_product(client, seller)
    path = f"products/{p['id']}"
    for fields in ({"category_id": "1"}, {"is_published": "false"}):
        edit = await client.patch(f"seller/{path}", headers=seller, json=fields)
        assert edit.status_code == 422
    hidden = await client.patch(f"admin/{path}", headers=admin, json={"is_hidden": "true"})
    assert hidden.status_code == 422
    banner = {"product_id": p["id"], "title": "Баннер", "is_active": True}
    for change in ({"product_id": True}, {"is_active": 1}):
        result = await client.put(
            "admin/promotions/banner", headers=admin, json=banner | change
        )
        assert result.status_code == 422
    assert (await client.get("promotions")).json() == []
    assert (await client.get("products?category_id=1&in_stock=true")).json()["total"] == 1


async def test_boolean_id_does_not_buy_product_one(client, seller, buyer, point):
    p = await create_product(client, seller)
    result = await client.post(
        "cart/items", headers=buyer, json={"product_id": True, "quantity": 1}
    )
    assert result.status_code == 422
    await add(client, buyer, p["id"])
    order = await checkout_request(client, buyer, point)
    order["json"]["pickup_point_id"] = True
    assert (await client.post("orders", **order)).status_code == 422
    assert (await client.get("orders", headers=buyer)).json() == []
    assert (await client.get("cart", headers=buyer)).json()["total_quantity"] == 1
