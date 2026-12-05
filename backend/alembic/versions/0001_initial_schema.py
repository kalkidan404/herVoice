"""initial safevoice schema including recording capture

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-05
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

import app.models  # noqa: F401
from app.db import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
        op.execute("CREATE EXTENSION IF NOT EXISTS citext;")
        try:
            op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        except Exception:
            pass

    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION safevoice_forbid_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Append-only table % cannot be modified or deleted', TG_TABLE_NAME;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        for tbl in (
            "content_snapshots",
            "evidence_status_history",
            "audit_logs",
            "reviews",
            "incident_status_history",
        ):
            op.execute(
                f"""
                CREATE TRIGGER trg_{tbl}_immutable
                BEFORE UPDATE OR DELETE ON {tbl}
                FOR EACH ROW EXECUTE FUNCTION safevoice_forbid_mutation();
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for tbl in (
            "content_snapshots",
            "evidence_status_history",
            "audit_logs",
            "reviews",
            "incident_status_history",
        ):
            op.execute(f"DROP TRIGGER IF EXISTS trg_{tbl}_immutable ON {tbl};")
        op.execute("DROP FUNCTION IF EXISTS safevoice_forbid_mutation();")
    Base.metadata.drop_all(bind=bind)
