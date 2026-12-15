from typing import Annotated

from fastapi import Depends, Request

from app.db.cache import Cache


async def get_cache(request: Request) -> Cache:
    return Cache(request.app.state.redis, request.app.state.settings.redis_prefix)


Store = Annotated[Cache, Depends(get_cache)]
