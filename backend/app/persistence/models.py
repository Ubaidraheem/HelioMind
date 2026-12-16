"""Portable SQLModel tables with lossless JSON snapshots."""

from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class SiteRecord(SQLModel, table=True):
    __tablename__ = "site_records"
    id: str = Field(primary_key=True, max_length=80)
    payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    created_at: str = Field(max_length=40)
    updated_at: str = Field(max_length=40)


class ScenarioRecord(SQLModel, table=True):
    __tablename__ = "scenario_records"
    id: str = Field(primary_key=True, max_length=36)
    name: str = Field(max_length=120)
    created_at: str = Field(max_length=40, index=True)
    input_hash: str = Field(max_length=64, index=True)
    request_payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    inputs_payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    results_payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    metadata_payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))


metadata = SQLModel.metadata
