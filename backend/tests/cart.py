async def add(client, buyer, product_id, quantity=1):
    res = await client.post(
        "cart/items", headers=buyer, json={"product_id": product_id, "quantity": quantity}
    )
    assert res.status_code == 201, res.text
    return res.json()
