"""Проверки выполняются только на пустой БД отдельного теста."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection, inspect, select

from app.core.config import Settings
from app.db.session import make_engine
from app.models import Base
from app.models.catalog import Category
from tests.database import migrate


def roundtrip(connection: Connection) -> None:
    migrate(connection, "base")
    assert set(inspect(connection).get_table_names()) <= {"alembic_version"}
    migrate(connection)
    context = MigrationContext.configure(connection)
    assert compare_metadata(context, Base.metadata) == []
    categories = connection.scalars(select(Category.name)).all()
    assert len(categories) == len(set(categories)) == 6


async def test_migrations_roundtrip(settings: Settings):
    engine = make_engine(settings.database_url)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(roundtrip)
    finally:
        await engine.dispose()
