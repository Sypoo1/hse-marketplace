"""Ограниченный прогон через Nginx отдельной локальной демоверсии."""

import argparse
import asyncio
from collections import Counter
from math import ceil
from time import perf_counter

from httpx import AsyncClient, HTTPError, Response

from app.scripts.seed import DEMO_PASSWORD

BASE = "http://127.0.0.1:58080/api/v1/"
READS = (
    ("products?size=24", "items", False),
    ("products?sort=rating&min_rating=4&in_stock=true", "items", False),
    ("products/13", "name", False),
    ("products/13/reviews", "items", False),
    ("promotions", "product", False),
    ("recommendations", "id", False),
    ("recommendations", "id", True),
    ("cart", "cart_version", True),
    ("users/me/views", "visits", True),
    ("products?q=Apple&sort=price_asc", "items", False),
)


def outcome(response: Response, field: str) -> str:
    if response.status_code != 200:
        return str(response.status_code)
    body = response.json()
    if isinstance(body, list):
        body = body[0] if body else {}
    return "ok" if isinstance(body, dict) and field in body else "invalid"


async def measure(client: AsyncClient, headers: dict[str, str], workers: int, count: int):
    results: Counter[str] = Counter()
    times = []

    async def shopper(offset: int):
        for i in range(offset, count, workers):
            route, field, private = READS[i % len(READS)]
            start = perf_counter()
            try:
                response = await client.get(route, headers=headers if private else {})
                results[outcome(response, field)] += 1
            except (HTTPError, ValueError) as error:
                results[type(error).__name__] += 1
            times.append((perf_counter() - start) * 1000)

    start = perf_counter()
    await asyncio.gather(*(shopper(i) for i in range(workers)))
    elapsed = perf_counter() - start
    times.sort()
    latency = {f"p{p}": round(times[ceil(count * p / 100) - 1], 1) for p in (50, 95, 99)}
    print(
        f"{workers=} {count=} seconds={elapsed:.2f} rps={count / elapsed:.1f} "
        f"ms={latency} {dict(results)}",
        flush=True,
    )
    if results["ok"] != count:
        raise RuntimeError("В ответах есть ошибки")


async def main(sustained: bool):
    async with AsyncClient(base_url=BASE, trust_env=False, timeout=10) as client:
        pair = await client.post(
            "auth/login", json={"login": "buyer2", "password": DEMO_PASSWORD}
        )
        pair.raise_for_status()
        headers = {"Authorization": "Bearer " + pair.json()["access_token"]}
        try:
            # Даём модели сигнал об интересах, чтобы проверить и персональную выдачу.
            (await client.get("products/13", headers=headers)).raise_for_status()
            print("Прогрев")
            await measure(client, headers, 4, 40)
            for workers, count in [(1, 100), (8, 400), (24, 960)]:
                await measure(client, headers, workers, count)
            if sustained:
                await measure(client, headers, 24, 12_000)
        finally:
            (await client.post("auth/logout", headers=headers)).raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sustained", action="store_true", help="Ещё 12 000 чтений")
    asyncio.run(main(parser.parse_args().sustained))
