from tests.accounts import new_seller
from tests.products import create_product


async def test_filters_and_access(client, admin, seller):
    other = await new_seller(client, admin, "second")
    categories = (await client.get("categories")).json()
    assert len(categories) >= 3
    a = await create_product(client, seller, price=4200)
    b = await create_product(client, other, price=4300)
    await create_product(client, seller, price=4100, stock=0, category_id=2)
    draft = await create_product(client, seller, is_published=False)
    assert (await client.get(f"products/{draft['id']}")).status_code == 404
    detail = (await client.get(f"products/{a['id']}")).json()
    assert detail["seller"] == a["seller"] and "is_hidden" not in detail
    params = {
        "category_id": 1,
        "min_price": 4200,
        "max_price": 4300,
        "min_rating": 0,
        "size": 1,
        "sort": "price_asc",
        "q": "нАуШнИкИ",
    }
    for page, expected in [(1, a), (2, b), (3, None)]:
        result = (await client.get("products", params=params | {"page": page})).json()
        assert result["total"] == 2
        assert [p["id"] for p in result["items"]] == ([expected["id"]] if expected else [])
    for params in (
        {"size": 0},
        {"page": 0},
        {"min_price": 10, "max_price": 9},
        {"min_rating": 6},
        {"sort": "cost"},
        {"q": "\x00"},
    ):
        assert (await client.get("products", params=params)).status_code == 422
    for params in ({"q": "%_"}, {"q": "' OR TRUE --"}, {"min_rating": 1}):
        assert (await client.get("products", params=params)).json()["items"] == []
    assert (await client.get("products?in_stock=true")).json()["total"] == 2
    filtered = await client.get("products", params={"seller_id": b["seller"]["id"]})
    public = {
        key: value for key, value in b.items() if key not in {"is_published", "is_hidden"}
    }
    assert filtered.json()["items"] == [public]
    assert (await client.get("seller/products")).status_code == 401
    assert (await client.get("seller/products", headers=other)).json()["items"] == [b]
    assert (await client.get("seller/products?size=1", headers=seller)).json()["total"] == 3
    assert (await client.get("admin/products", headers=admin)).json()["total"] == 4


async def test_hide_and_restore(client, admin, seller, buyer):
    p = await create_product(client, seller)
    url = f"products/{p['id']}"
    hide = {"is_hidden": True}
    assert (await client.patch("admin/" + url, json=hide, headers=seller)).status_code == 403
    assert (await client.get("admin/products", headers=buyer)).status_code == 403
    assert (await client.patch("admin/" + url, json=hide, headers=admin)).status_code == 200
    await client.patch(
        "seller/" + url, headers=seller, json={"is_published": True, "price": 100}
    )
    assert (await client.get(url)).status_code == 404
    assert (await client.get("products")).json()["total"] == 0
    assert (await client.get("seller/" + url, headers=seller)).json()["is_hidden"]
    await client.patch("admin/" + url, json={"is_hidden": False}, headers=admin)
    assert (await client.get(url)).json()["price"] == 100
    await client.delete("seller/" + url, headers=seller)
    assert (await client.get(url)).status_code == 404
    assert (await client.patch("admin/" + url, json=hide, headers=admin)).status_code == 404
