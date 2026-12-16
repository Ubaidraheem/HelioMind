"""Initial immutable scenario snapshots and editable site records."""

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "site_records",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
    )
    op.create_table(
        "scenario_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("input_hash", sa.String(64), nullable=False),
        sa.Column("request_payload", sa.JSON(), nullable=False),
        sa.Column("inputs_payload", sa.JSON(), nullable=False),
        sa.Column("results_payload", sa.JSON(), nullable=False),
        sa.Column("metadata_payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_scenario_records_created_at", "scenario_records", ["created_at"])
    op.create_index("ix_scenario_records_input_hash", "scenario_records", ["input_hash"])


def downgrade() -> None:
    op.drop_index("ix_scenario_records_input_hash", table_name="scenario_records")
    op.drop_index("ix_scenario_records_created_at", table_name="scenario_records")
    op.drop_table("scenario_records")
    op.drop_table("site_records")
