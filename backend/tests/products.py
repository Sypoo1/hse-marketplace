def product_data(**changes):
    return {
        "name": "Наушники",
        "description": "Проводные, длина кабеля 2 м",
        "category_id": 1,
        "price": 500000,
        "stock": 5,
        "is_published": True,
    } | changes


async def create_product(client, seller, **changes):
    response = await client.post(
        "seller/products", headers=seller, json=product_data(**changes)
    )
    assert response.status_code == 201, response.text
    return response.json()
