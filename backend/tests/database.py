from alembic.config import Config
from sqlalchemy import Connection

from alembic import command
from app.core.config import ROOT


def migrate(connection: Connection, revision: str = "head") -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["connection"] = connection
    if revision == "base":
        command.downgrade(config, revision)
    else:
        command.upgrade(config, revision)
