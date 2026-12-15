"""Сквозная покупка через TCP. Изолированные PostgreSQL и Redis берём из Compose."""

import asyncio
import socket

import pytest
import uvicorn
from httpx import AsyncClient

from tests.accounts import new_seller, new_user
from tests.cart import add
from tests.checkout import checkout_request, purchase
from tests.products import create_product


@pytest.fixture
async def live(app, http_hooks):
    # Lifespan уже запущен общей фикстурой. Порт выбирает ОС.
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            access_log=False,
            log_level="error",
            lifespan="off",
            timeout_graceful_shutdown=2,
        )
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(5):
                while not server.started:
                    if task.done():
                        await task
                        raise RuntimeError("Uvicorn не запустился")
                    await asyncio.sleep(0.01)
            async with AsyncClient(
                base_url=f"http://127.0.0.1:{port}/api/v1/", event_hooks=http_hooks, timeout=5
            ) as api:
                yield api
        finally:
            server.should_exit = True
            await task


async def test_live_checkout(live, admin):
    first = await new_seller(live, admin, "tech")
    second = await new_seller(live, admin, "urban")
    buyer = await new_user(live, "shopper")
    point = await live.post(
        "admin/pickup-points",
        headers=admin,
        json={"name": "Север", "address": "Тестовый квартал, 9"},
    )
    assert point.status_code == 201
    headphones = await create_product(live, first, price=500_000)
    bag = await create_product(live, second, name="Рюкзак", category_id=3, price=200_000)
    await add(live, buyer, headphones["id"])
    await add(live, buyer, bag["id"])
    order = await purchase(live, buyer, point.json()["id"])
    assert order["total"] == 700_000 and len(order["parts"]) == 2
    assert (await live.get("cart", headers=buyer)).json()["items"] == []
    url = f"orders/{order['id']}"
    sales = (await live.get("seller/orders", headers=first)).json()
    assert len(sales) == 1 and sales[0]["part"]["total"] == 500_000
    part_url = f"seller/orders/{sales[0]['part']['id']}"
    async with live.stream("GET", url + "/events", headers=buyer) as stream:
        assert stream.status_code == 200
        assert stream.headers["content-type"].startswith("text/event-stream")
        lines = stream.aiter_lines()
        assert await anext(lines) == "event: sync"
        res = await live.patch(part_url, headers=first, json={"status": "ready"})
        assert res.status_code == 200
        async with asyncio.timeout(4):
            async for line in lines:
                if line.startswith("event:"):
                    assert line == "event: changed"
                    break
            else:
                pytest.fail("Поток закрылся без обновления")
    await live.patch(part_url, headers=first, json={"status": "received"})
    # Повторное подключение восстанавливает состояние даже при пропуске события.
    async with live.stream("GET", url + "/events", headers=buyer) as stream:
        assert await anext(stream.aiter_lines()) == "event: sync"
        updated = (await live.get(url, headers=buyer)).json()
        assert [p["status"] for p in updated["parts"]] == ["received", "new"]
    assert (await live.get("orders", headers=buyer)).json() == [updated]
    data = {"stars": 5, "text": "Удобно носить"}
    for p, expected in [(headphones, 201), (bag, 403)]:
        res = await live.post(f"products/{p['id']}/reviews", headers=buyer, json=data)
        assert res.status_code == expected


async def test_retry_after_unread_checkout_response(live, buyer, seller, point):
    p = await create_product(live, seller, stock=7)
    await add(live, buyer, p["id"], 2)
    request = await checkout_request(live, buyer, point)
    # Сервер подтвердил транзакцию, но клиент не получил тело с номером заказа.
    async with live.stream("POST", "orders", **request) as first:
        assert first.status_code == 201
        assert not first.is_stream_consumed
    refilled = await add(live, buyer, p["id"], 2)
    repeats = await asyncio.gather(*(live.post("orders", **request) for _ in range(8)))
    assert all(r.status_code == 201 for r in repeats)
    history = (await live.get("orders", headers=buyer)).json()
    assert len(history) == 1
    assert all(r.json() == history[0] for r in repeats)
    assert (await live.get(f"products/{p['id']}")).json()["stock"] == 5
    assert (await live.get("cart", headers=buyer)).json() == refilled
    second = await purchase(live, buyer, point)
    assert second["id"] != history[0]["id"]
    assert (await live.get(f"products/{p['id']}")).json()["stock"] == 3
