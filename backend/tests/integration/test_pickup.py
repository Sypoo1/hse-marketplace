async def test_manage_pickup(client, admin, buyer):
    data = {"name": "Центр", "address": "Тестовая улица, 9"}
    assert (await client.get("pickup-points")).json() == []
    assert (
        await client.post("admin/pickup-points", json=data, headers=buyer)
    ).status_code == 403
    result = await client.post("admin/pickup-points", json=data, headers=admin)
    assert result.status_code == 201
    assert (
        await client.post("admin/pickup-points", json=data, headers=admin)
    ).status_code == 409
    wrong = await client.post(
        "admin/pickup-points", json=data | {"address": " "}, headers=admin
    )
    assert wrong.status_code == 422
    assert (await client.get("pickup-points")).json() == [result.json()]
