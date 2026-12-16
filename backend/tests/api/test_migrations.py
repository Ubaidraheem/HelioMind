"""Production migrations, schema compatibility and re-opening use real SQLModel/SQLite."""

from pathlib import Path

from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.persistence.models import metadata
from app.services.database import Database, migration_config


def test_clean_upgrade_downgrade_and_reupgrade_use_alembic(tmp_path: Path) -> None:
    database = Database(f"sqlite:///{(tmp_path / 'migrate.db').as_posix()}")
    database.initialize()
    assert {"site_records", "scenario_records", "alembic_version"} <= set(
        inspect(database.engine).get_table_names()
    )
    with database.engine.connect() as connection:
        assert (
            connection.execute(text("select version_num from alembic_version")).scalar_one()
            == "0001_initial"
        )
    database.initialize()
    with database.engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.downgrade(config, "base")
    assert "scenario_records" not in inspect(database.engine).get_table_names()
    database.initialize()
    assert "scenario_records" in inspect(database.engine).get_table_names()
    database.close()


def test_table_definitions_compile_for_postgresql_without_a_server() -> None:
    # SQLAlchemy's dialect factory has no typed constructor; project code remains strict.
    dialect = postgresql.dialect()  # type: ignore[no-untyped-call]
    for name in ("site_records", "scenario_records"):
        statement = str(CreateTable(metadata.tables[name]).compile(dialect=dialect))
        assert "JSON" in statement and "CREATE TABLE" in statement
        assert "AUTOINCREMENT" not in statement
