import pytest
from pydantic import SecretStr

from app.scripts.seed import DEMO_PASSWORD, seed
from tests.accounts import bearer, login_pair


async def test_demo_can_restart_without_reset(app, client, settings):
    settings.demo = True
    async with app.state.sessions.begin() as db:
        await seed(db, settings)
    for login in ["admin", "tech", "urban", "buyer", "buyer2"]:
        headers = bearer(await login_pair(client, login, DEMO_PASSWORD))
        profile = (await client.get("users/me", headers=headers)).json()
        assert profile["is_admin"] == (login == "admin")
        assert bool(profile["seller"]) == (login in ["tech", "urban"])
    assert len((await client.get("pickup-points")).json()) == 2
    products = (await client.get("products?size=100")).json()["items"]
    assert len(products) == 30
    assert len({p["category"]["id"] for p in products}) == 6
    for p in products:
        assert p["review_count"] >= 1 and p["stock"] > 0
        assert (await client.get("http://test" + p["image_url"])).status_code == 200
    headphones = (await client.get("promotions")).json()[0]["product"]
    assert headphones["seller"]["name"] == "TechStore"
    url = f"products/{headphones['id']}"
    tech = bearer(await login_pair(client, "tech", DEMO_PASSWORD))
    updated = await client.patch(
        "seller/" + url, headers=tech, json={"price": 9900, "stock": 2}
    )
    assert updated.status_code == 200
    async with app.state.sessions.begin() as db:
        await seed(db, settings)
    assert (await client.get("products")).json()["total"] == 30
    assert (await client.get(url)).json()["price"] == 9900
    assert (await client.get(url)).json()["stock"] == 2
    settings.demo = False
    async with app.state.sessions.begin() as db:
        with pytest.raises(ValueError, match="демоданные"):
            await seed(db, settings)


@pytest.mark.parametrize(
    "password",
    [None, SecretStr(""), SecretStr("short"), SecretStr(" " * 8), SecretStr(DEMO_PASSWORD)],
)
async def test_private_start_requires_admin(app, settings, password):
    settings.admin_password = password
    async with app.state.sessions.begin() as db:
        with pytest.raises(ValueError, match="MARKET_ADMIN_PASSWORD"):
            await seed(db, settings)


async def test_private_mode(app, client, settings):
    settings.admin_password = SecretStr("local-secret")
    async with app.state.sessions.begin() as db:
        await seed(db, settings)
    assert (await client.get("products")).json()["total"] == 0
    admin = bearer(await login_pair(client, "admin", "local-secret"))
    assert (await client.get("users/me", headers=admin)).json()["is_admin"]
    settings.admin_password = None
    async with app.state.sessions.begin() as db:
        await seed(db, settings)
    await login_pair(client, "admin", "local-secret")
