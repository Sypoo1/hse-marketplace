from uuid import uuid4

import pytest
from sqlalchemy import update

from app.models.accounts import User

PASSWORD = "test-password"


async def register(client, login, password=PASSWORD):
    data = {"login": login, "password": password, "first_name": "Имя", "last_name": "Фамилия"}
    res = await client.post("auth/register", json=data)
    assert res.status_code == 201, res.text
    return res.json()


async def login_pair(client, login, password=PASSWORD):
    res = await client.post("auth/login", json={"login": login, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


def bearer(tokens):
    return {"Authorization": "Bearer " + tokens["access_token"]}


async def new_user(client, login=None):
    username = login or "test_" + uuid4().hex
    await register(client, username)
    return bearer(await login_pair(client, username))


@pytest.fixture
async def admin(client, app):
    headers = await new_user(client, "admin")
    async with app.state.sessions.begin() as db:
        await db.execute(update(User).where(User.login == "admin").values(is_admin=True))
    return headers


@pytest.fixture
async def buyer(client):
    return await new_user(client, "buyer")


async def new_seller(client, admin, login):
    headers = await new_user(client, login)
    created = await client.post(
        "admin/sellers", json={"login": login, "name": "Shop " + login}, headers=admin
    )
    assert created.status_code == 201, created.text
    return headers


@pytest.fixture
async def seller(client, admin):
    return await new_seller(client, admin, "one")
