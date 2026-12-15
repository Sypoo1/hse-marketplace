from typing import Annotated

from fastapi import Depends, Request

from app.api.dependencies.auth import Config
from app.db.cache import Cache


async def get_cache(request: Request, config: Config) -> Cache:
    return Cache(request.app.state.redis, config.redis_prefix)


Store = Annotated[Cache, Depends(get_cache)]
