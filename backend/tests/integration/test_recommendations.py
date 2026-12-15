from unittest.mock import AsyncMock, Mock

import pytest
from catboost import CatBoostError
from redis.exceptions import RedisError

from app.scripts.train import train
from tests.products import create_product


@pytest.fixture
def model_path(tmp_path):
    path = tmp_path / "recommendations.cbm"
    train(path)
    return path


async def test_actual_model_and_fallback(client, app, seller, buyer, admin, monkeypatch):
    assert app.state.model is not None
    viewed = []
    candidates = []
    for group in (1, 2):
        viewed.append((await create_product(client, seller, category_id=group))["id"])
        candidates.append((await create_product(client, seller, category_id=group))["id"])
    await create_product(client, seller, stock=0)
    await create_product(client, seller, is_published=False)
    for i, headers in enumerate([buyer, admin]):
        await client.get(f"products/{viewed[i]}", headers=headers)
        result = (await client.get("recommendations", headers=headers)).json()
        ids = [p["id"] for p in result]
        assert set(ids) == {*candidates, viewed[1 - i]}
        assert ids[0] == candidates[i]
    for headers in [buyer, admin]:
        await client.get(f"products/{candidates[1]}", headers=headers)
    monkeypatch.setattr(app.state.redis, "get", AsyncMock(side_effect=RedisError()))
    top = (await client.get("recommendations?limit=1")).json()
    assert len(top) == 1 and top[0]["id"] == candidates[1]
    broken = Mock()
    broken.predict_proba.side_effect = CatBoostError("Модель недоступна")
    app.state.model = broken
    failed = await client.get("recommendations", headers=buyer)
    assert failed.status_code == 200 and broken.predict_proba.called
    app.state.model = None
    fallback = (await client.get("recommendations", headers=buyer)).json()
    assert failed.json() == fallback
    assert [p["id"] for p in fallback] == [viewed[1], candidates[0]]
    assert (await client.get("recommendations?limit=0")).status_code == 422


async def test_limit_checked_before_ranking(client, app, monkeypatch):
    cached = AsyncMock()
    monkeypatch.setattr(app.state.redis, "get", cached)
    for limit in [0, 51, "bad"]:
        response = await client.get("recommendations", params={"limit": limit})
        assert response.status_code == 422
    cached.assert_not_called()
