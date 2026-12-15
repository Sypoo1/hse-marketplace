from dataclasses import dataclass

from redis.asyncio import Redis


@dataclass(frozen=True)
class Cache:
    client: Redis
    prefix: str

    def key(self, name: str) -> str:
        return f"{self.prefix}:{name}"
