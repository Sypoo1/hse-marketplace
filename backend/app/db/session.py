from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


def make_engine(url: str):
    return create_async_engine(url, hide_parameters=True, pool_pre_ping=True)


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    # Изменения подтверждает владелец операции. При ошибке close откатит транзакцию.
    sessions: async_sessionmaker[AsyncSession] = request.app.state.sessions
    async with sessions() as session:
        yield session


DB = Annotated[AsyncSession, Depends(get_db, scope="function")]
