"""CLI and shared-connection programmatic migrations."""

import os
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

from app.persistence.models import metadata

config = context.config


def run() -> None:
    url = os.getenv("HELIOMIND_DATABASE_URL", config.get_main_option("sqlalchemy.url"))
    if not url:
        raise RuntimeError("a database URL is required for migrations")
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    supplied = config.attributes.get("connection")
    if supplied is not None:
        context.configure(connection=supplied, target_metadata=metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = create_engine(url)
    filename = engine.url.database
    if engine.url.get_backend_name() == "sqlite" and filename and filename != ":memory:":
        Path(filename).resolve().parent.mkdir(parents=True, exist_ok=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run()
