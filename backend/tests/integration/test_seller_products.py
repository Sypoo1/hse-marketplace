from tests.accounts import new_seller
from tests.products import create_product, product_data


async def test_manage_own_product(client, seller, admin, buyer):
    other = await new_seller(client, admin, "other")
    created = await create_product(client, seller)
    product = created["id"]
    url = f"seller/products/{product}"
    assert (await client.get(url, headers=seller)).json() == created
    assert (await client.get(url, headers=buyer)).status_code == 403
    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.patch(url, headers=other, json={"price": 1})).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404
    edited = await client.patch(
        url,
        headers=seller,
        json={"category_id": 2, "price": 89000, "stock": 0, "is_published": False},
    )
    assert edited.status_code == 200
    assert edited.json()["category"]["id"] == 2
    assert not edited.json()["available"]
    assert edited.json()["price"] == 89000
    assert (await client.delete(url, headers=seller)).status_code == 204
    assert (await client.get(url, headers=seller)).status_code == 404


async def test_invalid_changes(client, seller):
    for changes in (
        {"stock": -1},
        {"price": 0},
        {"price": 1.5},
        {"category_id": 999},
        {"seller_id": 3},
        {"description": " "},
        {"name": "bad\x00name"},
    ):
        res = await client.post("seller/products", headers=seller, json=product_data(**changes))
        assert res.status_code == 422
    created = await create_product(client, seller)
    url = f"seller/products/{created['id']}"
    for changes in (
        {"price": None},
        {},
        {"is_hidden": False},
        {"category_id": 999},
        {"price": 0},
    ):
        assert (await client.patch(url, headers=seller, json=changes)).status_code == 422
    assert (await client.get(url, headers=seller)).json() == created
