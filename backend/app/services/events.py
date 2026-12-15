"""События только подсказывают перечитать заказ. Источником статусов остаётся БД."""

import logging
from collections.abc import AsyncIterator
from time import monotonic

from redis.exceptions import RedisError

from app.db.cache import Cache

log = logging.getLogger(__name__)


async def notify_order(cache: Cache, order_id: int) -> None:
    try:
        await cache.client.publish(cache.key(f"order:{order_id}"), "changed")
    except RedisError:
        # Изменение уже сохранено. Отсутствие подписчика или брокера не отменяет выдачу.
        log.warning("Не удалось отправить обновление заказа")


async def events(cache: Cache, order_id: int) -> AsyncIterator[str]:
    try:
        async with cache.client.pubsub() as channel:
            await channel.subscribe(cache.key(f"order:{order_id}"))
            await channel.get_message(timeout=2)
            yield "event: sync\ndata: {}\n\n"
            # Переподключение ограничивает срок подписки и повторно проверяет права.
            end = monotonic() + 45
            heartbeat = monotonic() + 12
            while monotonic() < end:
                message = await channel.get_message(ignore_subscribe_messages=True, timeout=1)
                if message is not None:
                    yield "event: changed\ndata: {}\n\n"
                elif monotonic() >= heartbeat:
                    yield ": keep-alive\n\n"
                    heartbeat = monotonic() + 12
    except RedisError:
        log.warning("Подписка на заказ недоступна, клиент перечитает статус")
        yield "event: sync\ndata: {}\n\n"
