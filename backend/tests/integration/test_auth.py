import asyncio
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.models.accounts import RefreshToken, User
from tests.accounts import PASSWORD, bearer, login_pair, new_user, register


async def test_register_and_validate(client, app):
    created = await register(client, "Buyer")
    assert created == {
        "id": created["id"],
        "login": "buyer",
        "first_name": "Имя",
        "last_name": "Фамилия",
        "is_admin": False,
        "seller": None,
    }
    data = {"login": "buyer", "password": PASSWORD, "first_name": "Имя", "last_name": "Фамилия"}
    assert (await client.post("auth/register", json=data)).status_code == 409
    for extra in (
        {"login": " "},
        {"first_name": " "},
        {"password": "tiny"},
        {"password": " " * 10},
        {"is_admin": True},
    ):
        res = await client.post("auth/register", json=data | extra)
        assert res.status_code == 422
        assert PASSWORD not in res.text
    async with app.state.sessions() as db:
        user = (await db.scalars(select(User))).one()
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
    response = await client.post(
        "auth/login", json={"login": "buyer", "password": "badpassword"}
    )
    assert response.status_code == 401
    assert (await client.get("users/me")).status_code == 401


async def test_rotation_and_logout(client, app):
    await register(client, "tester")
    pair = await login_pair(client, "tester")
    async with app.state.sessions() as db:
        digest = (await db.scalars(select(RefreshToken.digest))).one()
        assert digest != pair["refresh_token"]
    request = {"refresh_token": pair["refresh_token"]}
    responses = await asyncio.gather(
        *[client.post("auth/refresh", json=request) for _ in range(2)]
    )
    assert sorted(r.status_code for r in responses) == [200, 401]
    renewed = next(r.json() for r in responses if r.is_success)
    assert renewed["refresh_token"] != pair["refresh_token"]
    headers = bearer(renewed)
    assert (await client.get("users/me", headers=headers)).json()["login"] == "tester"
    assert (await client.post("auth/logout", headers=headers)).status_code == 204
    assert (await client.get("users/me", headers=headers)).status_code == 401
    res = await client.post("auth/refresh", json={"refresh_token": renewed["refresh_token"]})
    assert res.status_code == 401


async def test_expired_tokens(client, app, settings):
    headers = await new_user(client, "expired")
    pair = await login_pair(client, "expired")
    async with app.state.sessions.begin() as db:
        session = (
            await db.scalars(select(RefreshToken).order_by(RefreshToken.expires_at))
        ).first()
        expired = datetime.now(UTC) - timedelta(days=1)
        token = jwt.encode(
            {"sub": str(session.id), "exp": expired}, settings.jwt_secret.get_secret_value()
        )
        assert (
            await client.get("users/me", headers=bearer({"access_token": token}))
        ).status_code == 401
        assert (await client.get("users/me", headers=headers)).status_code == 200
        for row in await db.scalars(select(RefreshToken)):
            row.expires_at = expired
    assert (await client.get("users/me", headers=headers)).status_code == 401
    res = await client.post("auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert res.status_code == 401


async def test_password_change_ends_all_sessions(client, buyer):
    second = await login_pair(client, "buyer")
    pw = {"current_password": "notmysecret", "new_password": "long-new-password"}
    assert (
        await client.post("auth/change-password", json=pw, headers=buyer)
    ).status_code == 400
    pw["current_password"] = PASSWORD
    blank = pw | {"new_password": " " * 10}
    invalid = await client.post("auth/change-password", json=blank, headers=buyer)
    assert invalid.status_code == 422
    same = pw | {"new_password": PASSWORD}
    unchanged = await client.post("auth/change-password", json=same, headers=buyer)
    assert unchanged.status_code == 422
    assert (
        await client.post("auth/change-password", json=pw, headers=buyer)
    ).status_code == 204
    for session in (buyer, bearer(second)):
        assert (await client.get("users/me", headers=session)).status_code == 401
    assert (
        await client.post("auth/login", json={"login": "buyer", "password": PASSWORD})
    ).status_code == 401
    await login_pair(client, "buyer", pw["new_password"])
