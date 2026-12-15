async def test_seller_assignment(client, admin, buyer):
    data = {"login": "Buyer", "name": "Книги"}
    assert (await client.post("admin/sellers", json=data)).status_code == 401
    assert (await client.post("admin/sellers", json=data, headers=buyer)).status_code == 403
    assert (await client.get("admin/sellers", headers=buyer)).status_code == 403
    missing = await client.post(
        "admin/sellers", json=data | {"login": "unknown"}, headers=admin
    )
    assert missing.status_code == 404
    assert (await client.get("users/me", headers=buyer)).json()["seller"] is None
    created = await client.post("admin/sellers", json=data, headers=admin)
    assert created.status_code == 201
    profile = (await client.get("users/me", headers=buyer)).json()
    assert profile["seller"] == created.json()
    assert profile["is_admin"] is False
    assert profile["login"] == "buyer"
    duplicate = await client.post(
        "admin/sellers", json=data | {"name": "Другой"}, headers=admin
    )
    assert duplicate.status_code == 409
    assert (await client.get("admin/sellers", headers=admin)).json() == [created.json()]
