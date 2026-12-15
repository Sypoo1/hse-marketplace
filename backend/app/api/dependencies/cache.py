from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.api.dependencies.auth import Config


@dataclass(frozen=True)
class Cache:
    client: Redis
    prefix: str

    def key(self, name: str) -> str:
        return f"{self.prefix}:{name}"


async def get_cache(request: Request, config: Config) -> Cache:
    return Cache(request.app.state.redis, config.redis_prefix)


Store = Annotated[Cache, Depends(get_cache)]
