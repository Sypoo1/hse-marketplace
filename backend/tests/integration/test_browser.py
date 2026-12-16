from uuid import uuid4

from sqlalchemy import select

from app.api.dependencies.browser import COOKIE_PATH
from app.models.accounts import RefreshToken
from tests.accounts import PASSWORD, bearer, register


async def web_login(client, login):
    tab = {"X-Polka-Tab": str(uuid4())}
    response = await client.post(
        "auth/browser/login", json={"login": login, "password": PASSWORD}, headers=tab
    )
    assert response.status_code == 200
    assert set(response.json()) == {"access_token", "token_type"}
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert f"Path={COOKIE_PATH}" in cookie and "Domain=" not in cookie
    assert ("Secure" in cookie) == (client.base_url.scheme == "https")
    return tab, response


async def test_independent_browser_sessions_and_logout(client):
    client.base_url = "https://test/api/v1/"
    for login in ("buyer", "seller"):
        await register(client, login)
    tab, first = await web_login(client, "buyer")
    other, second = await web_login(client, "seller")
    assert len(client.cookies) == 2
    me = await client.get("users/me", headers=bearer(first.json()))
    assert me.json()["login"] == "buyer"
    assert "cookie" not in me.request.headers
    assert (
        await client.post("auth/browser/refresh", headers={"X-Polka-Tab": str(uuid4())})
    ).status_code == 401
    refresh = await client.post("auth/browser/refresh", headers=tab)
    assert set(refresh.json()) == {"access_token", "token_type"}
    assert refresh.headers["set-cookie"] != first.headers["set-cookie"]
    assert (await client.get("users/me", headers=bearer(refresh.json()))).json()[
        "login"
    ] == "buyer"
    headers = tab | bearer(refresh.json())
    assert (await client.post("auth/logout", headers=headers)).status_code == 204
    assert len(client.cookies) == 1
    assert (await client.post("auth/browser/refresh", headers=tab)).status_code == 401
    assert (await client.get("users/me", headers=headers)).status_code == 401
    renewed = await client.post("auth/browser/refresh", headers=other)
    assert renewed.status_code == 200
    profile = await client.get("users/me", headers=bearer(renewed.json()))
    assert profile.json()["login"] == "seller"
    assert (await client.get("users/me", headers=bearer(second.json()))).is_success


async def test_cookie_login_guards_and_password_change(client, app):
    client.base_url = "http://localhost:58080/api/v1/"
    await register(client, "user")
    data = {"login": "user", "password": PASSWORD}
    missing = await client.post("auth/browser/login", json=data)
    assert missing.status_code == 422
    cross = {"Origin": "https://example.org", "X-Polka-Tab": str(uuid4())}
    denied = await client.post("auth/browser/login", json=data, headers=cross)
    assert denied.status_code == 403
    async with app.state.sessions() as db:
        assert await db.scalar(select(RefreshToken.id)) is None

    tab, response = await web_login(client, "user")
    other, _ = await web_login(client, "user")
    refused = await client.post("auth/browser/refresh", headers=cross | tab)
    assert refused.status_code == 403
    ok = await client.post(
        "auth/browser/refresh", headers=tab | {"Origin": "http://localhost:58080"}
    )
    assert ok.status_code == 200
    assert "refresh_token" not in ok.json()
    changed = await client.post(
        "auth/change-password",
        headers=tab | bearer(response.json()),
        json={"current_password": PASSWORD, "new_password": "new-demo-password"},
    )
    assert changed.status_code == 204
    assert len(client.cookies) == 1
    assert (await client.post("auth/browser/refresh", headers=other)).status_code == 401
