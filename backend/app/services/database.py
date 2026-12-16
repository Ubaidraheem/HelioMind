"""One engine, request-scoped sessions, schema created only through Alembic."""

import os
from pathlib import Path
from threading import Lock

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

BACKEND = Path(__file__).resolve().parents[2]
_migration_lock = Lock()


def default_database_url() -> str:
    return os.getenv(
        "HELIOMIND_DATABASE_URL", f"sqlite:///{(BACKEND / 'data' / 'heliomind.db').as_posix()}"
    )


def migration_config() -> Config:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    return config


class Database:
    def __init__(self, url: str | None = None) -> None:
        selected = url or default_database_url()
        if selected.startswith("sqlite"):
            kwargs = {"check_same_thread": False, "timeout": 10.0}
            if selected in ("sqlite://", "sqlite:///:memory:"):
                self.engine: Engine = create_engine(
                    selected, connect_args=kwargs, poolclass=StaticPool
                )
            else:
                self.engine = create_engine(selected, connect_args=kwargs)
        else:
            self.engine = create_engine(selected)

    def initialize(self) -> None:
        if self.engine.url.get_backend_name() == "sqlite":
            name = self.engine.url.database
            if name and name != ":memory:":
                Path(name).resolve().parent.mkdir(parents=True, exist_ok=True)
        with _migration_lock, self.engine.begin() as connection:
            config = migration_config()
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    def close(self) -> None:
        self.engine.dispose()
