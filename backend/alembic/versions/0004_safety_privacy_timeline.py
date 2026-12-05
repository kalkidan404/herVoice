"""add evidence_share_links and incident_timeline_events

Revision ID: 0004_safety_privacy_timeline
Revises: 0003_auth_registration_tokens
Create Date: 2026-12-05
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_safety_privacy_timeline"
down_revision = "0003_auth_registration_tokens"
branch_labels = None
depends_on = None


def _has_index(inspector: sa.Inspector, table: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("evidence_share_links"):
        op.create_table(
            "evidence_share_links",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("created_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("token_hash", sa.String(128), unique=True, nullable=False),
            sa.Column("scope", sa.String(32), nullable=False, server_default="READ_METADATA"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("access_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("scope IN ('READ_METADATA', 'READ_WITH_FILES')", name="ck_share_link_scope"),
        )
    if not _has_index(inspector, "evidence_share_links", "ix_evidence_share_links_evidence_record_id"):
        op.create_index("ix_evidence_share_links_evidence_record_id", "evidence_share_links", ["evidence_record_id"])

    if not inspector.has_table("incident_timeline_events"):
        op.create_table(
            "incident_timeline_events",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("sequence_no", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("event_date_or_time", sa.String(120), nullable=True),
            sa.Column("is_time_uncertain", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("origin", sa.String(32), nullable=False, server_default="AI_SUGGESTED"),
            sa.Column("ai_original_summary", sa.Text(), nullable=True),
            sa.Column("ai_pattern_flags_json", sa.Text(), nullable=True),
            sa.Column("ai_confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("ai_uncertainty_note", sa.Text(), nullable=True),
            sa.Column("human_approved_summary", sa.Text(), nullable=True),
            sa.Column("human_approved_time", sa.String(120), nullable=True),
            sa.Column("review_status", sa.String(32), nullable=False, server_default="PENDING_REVIEW"),
            sa.Column("reviewed_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("origin IN ('AI_SUGGESTED', 'HUMAN_ADDED')", name="ck_timeline_origin"),
            sa.CheckConstraint("review_status IN ('PENDING_REVIEW', 'APPROVED', 'EDITED', 'REJECTED')", name="ck_timeline_review_status"),
        )
    if not _has_index(inspector, "incident_timeline_events", "ix_incident_timeline_events_evidence_record_id"):
        op.create_index("ix_incident_timeline_events_evidence_record_id", "incident_timeline_events", ["evidence_record_id"])
    if not _has_index(inspector, "incident_timeline_events", "ix_incident_timeline_events_incident_id"):
        op.create_index("ix_incident_timeline_events_incident_id", "incident_timeline_events", ["incident_id"])


def downgrade() -> None:
    op.drop_table("incident_timeline_events")
    op.drop_table("evidence_share_links")
