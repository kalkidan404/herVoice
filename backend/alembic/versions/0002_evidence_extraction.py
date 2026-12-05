"""add structured evidence extraction tables

Revision ID: 0002_evidence_extraction
Revises: 0001_initial
Create Date: 2026-12-05
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_evidence_extraction"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _has_index(inspector: sa.Inspector, table: str, index_name: str) -> bool:
    return any(idx["name"] == index_name for idx in inspector.get_indexes(table))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("evidence_extraction_jobs"):
        op.create_table(
            "evidence_extraction_jobs",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_file_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True),
            sa.Column("frame_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True),
            sa.Column("recording_session_id", sa.Uuid(as_uuid=True), sa.ForeignKey("recording_sessions.id", ondelete="SET NULL"), nullable=True),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("source_kind", sa.String(32), nullable=False, server_default="INSTANT_SCREENSHOT"),
            sa.Column("status", sa.String(32), nullable=False, server_default="PENDING"),
            sa.Column("ocr_engine", sa.String(64), nullable=True),
            sa.Column("extraction_method", sa.String(64), nullable=False, server_default="ocr_structured_v1"),
            sa.Column("raw_ocr_text", sa.Text(), nullable=True),
            sa.Column("ocr_blocks_json", sa.Text(), nullable=True),
            sa.Column("overall_confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("source_kind IN ('INSTANT_SCREENSHOT', 'RECORDING_FRAME')", name="ck_extraction_job_source_kind"),
            sa.CheckConstraint("status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED')", name="ck_extraction_job_status"),
        )
    if not _has_index(inspector, "evidence_extraction_jobs", "ix_evidence_extraction_jobs_evidence_record_id"):
        op.create_index("ix_evidence_extraction_jobs_evidence_record_id", "evidence_extraction_jobs", ["evidence_record_id"])
    if not _has_index(inspector, "evidence_extraction_jobs", "ix_evidence_extraction_jobs_incident_id"):
        op.create_index("ix_evidence_extraction_jobs_incident_id", "evidence_extraction_jobs", ["incident_id"])
    if not _has_index(inspector, "evidence_extraction_jobs", "ix_extraction_jobs_evidence_status"):
        op.create_index("ix_extraction_jobs_evidence_status", "evidence_extraction_jobs", ["evidence_record_id", "status"])

    if not inspector.has_table("extracted_source_metadata"):
        op.create_table(
            "extracted_source_metadata",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("extraction_job_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_file_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True),
            sa.Column("frame_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("platform_name", sa.String(64), nullable=True),
            sa.Column("visible_url", sa.Text(), nullable=True),
            sa.Column("conversation_or_post_ref", sa.String(255), nullable=True),
            sa.Column("capture_timestamp_raw", sa.String(120), nullable=True),
            sa.Column("exact_visible_text", sa.Text(), nullable=True),
            sa.Column("bbox_json", sa.Text(), nullable=True),
            sa.Column("extraction_method", sa.String(64), nullable=False, server_default="ocr_structured_v1"),
            sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("verification_status", sa.String(32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("corrected_platform_name", sa.String(64), nullable=True),
            sa.Column("corrected_visible_url", sa.Text(), nullable=True),
            sa.Column("corrected_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')", name="ck_extracted_source_verification"),
        )
    if not _has_index(inspector, "extracted_source_metadata", "ix_extracted_source_metadata_extraction_job_id"):
        op.create_index("ix_extracted_source_metadata_extraction_job_id", "extracted_source_metadata", ["extraction_job_id"])
    if not _has_index(inspector, "extracted_source_metadata", "ix_extracted_source_metadata_evidence_record_id"):
        op.create_index("ix_extracted_source_metadata_evidence_record_id", "extracted_source_metadata", ["evidence_record_id"])

    if not inspector.has_table("extracted_accounts"):
        op.create_table(
            "extracted_accounts",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("extraction_job_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_file_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True),
            sa.Column("frame_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("dedup_key", sa.String(255), nullable=True),
            sa.Column("possible_duplicate_of_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True),
            sa.Column("display_name", sa.String(200), nullable=True),
            sa.Column("username_or_handle", sa.String(200), nullable=True),
            sa.Column("profile_name", sa.String(200), nullable=True),
            sa.Column("visible_account_id", sa.String(128), nullable=True),
            sa.Column("profile_url", sa.Text(), nullable=True),
            sa.Column("bio_or_description", sa.Text(), nullable=True),
            sa.Column("profile_image_ref", sa.Text(), nullable=True),
            sa.Column("participant_role", sa.String(32), nullable=False, server_default="PARTICIPANT"),
            sa.Column("exact_visible_text", sa.Text(), nullable=True),
            sa.Column("bbox_json", sa.Text(), nullable=True),
            sa.Column("extraction_method", sa.String(64), nullable=False, server_default="ocr_structured_v1"),
            sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("verification_status", sa.String(32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("corrected_display_name", sa.String(200), nullable=True),
            sa.Column("corrected_username_or_handle", sa.String(200), nullable=True),
            sa.Column("corrected_participant_role", sa.String(32), nullable=True),
            sa.Column("corrected_notes", sa.Text(), nullable=True),
            sa.Column("corrected_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("participant_role IN ('SENDER', 'RECIPIENT', 'PARTICIPANT', 'MENTIONED', 'UNKNOWN')", name="ck_extracted_account_role"),
            sa.CheckConstraint("verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')", name="ck_extracted_account_verification"),
        )
    if not _has_index(inspector, "extracted_accounts", "ix_extracted_accounts_extraction_job_id"):
        op.create_index("ix_extracted_accounts_extraction_job_id", "extracted_accounts", ["extraction_job_id"])
    if not _has_index(inspector, "extracted_accounts", "ix_extracted_accounts_evidence_record_id"):
        op.create_index("ix_extracted_accounts_evidence_record_id", "extracted_accounts", ["evidence_record_id"])
    if not _has_index(inspector, "extracted_accounts", "ix_extracted_accounts_ev_dedup"):
        op.create_index("ix_extracted_accounts_ev_dedup", "extracted_accounts", ["evidence_record_id", "dedup_key"])

    if not inspector.has_table("extracted_participants"):
        op.create_table(
            "extracted_participants",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("extraction_job_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_file_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True),
            sa.Column("frame_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("account_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True),
            sa.Column("participant_label", sa.String(200), nullable=True),
            sa.Column("role", sa.String(32), nullable=False, server_default="PARTICIPANT"),
            sa.Column("exact_visible_text", sa.Text(), nullable=True),
            sa.Column("bbox_json", sa.Text(), nullable=True),
            sa.Column("extraction_method", sa.String(64), nullable=False, server_default="ocr_structured_v1"),
            sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("verification_status", sa.String(32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("corrected_role", sa.String(32), nullable=True),
            sa.Column("corrected_label", sa.String(200), nullable=True),
            sa.Column("corrected_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("role IN ('SENDER', 'RECIPIENT', 'PARTICIPANT')", name="ck_extracted_participant_role"),
            sa.CheckConstraint("verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')", name="ck_extracted_participant_verification"),
        )
    if not _has_index(inspector, "extracted_participants", "ix_extracted_participants_extraction_job_id"):
        op.create_index("ix_extracted_participants_extraction_job_id", "extracted_participants", ["extraction_job_id"])
    if not _has_index(inspector, "extracted_participants", "ix_extracted_participants_evidence_record_id"):
        op.create_index("ix_extracted_participants_evidence_record_id", "extracted_participants", ["evidence_record_id"])

    if not inspector.has_table("extracted_messages"):
        op.create_table(
            "extracted_messages",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("extraction_job_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_extraction_jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("evidence_file_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True),
            sa.Column("frame_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_frames.id", ondelete="SET NULL"), nullable=True),
            sa.Column("incident_id", sa.Uuid(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("sender_account_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True),
            sa.Column("recipient_account_id", sa.Uuid(as_uuid=True), sa.ForeignKey("extracted_accounts.id", ondelete="SET NULL"), nullable=True),
            sa.Column("sender_label", sa.String(200), nullable=True),
            sa.Column("recipient_label", sa.String(200), nullable=True),
            sa.Column("sequence_no", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("message_content", sa.Text(), nullable=True),
            sa.Column("visible_timestamp", sa.String(120), nullable=True),
            sa.Column("platform_indicator", sa.String(64), nullable=True),
            sa.Column("exact_visible_text", sa.Text(), nullable=True),
            sa.Column("bbox_json", sa.Text(), nullable=True),
            sa.Column("extraction_method", sa.String(64), nullable=False, server_default="ocr_structured_v1"),
            sa.Column("confidence", sa.Numeric(4, 3), nullable=True),
            sa.Column("verification_status", sa.String(32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("corrected_sender_label", sa.String(200), nullable=True),
            sa.Column("corrected_recipient_label", sa.String(200), nullable=True),
            sa.Column("corrected_message_content", sa.Text(), nullable=True),
            sa.Column("corrected_visible_timestamp", sa.String(120), nullable=True),
            sa.Column("corrected_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("verification_status IN ('UNVERIFIED', 'VERIFIED', 'CORRECTED', 'DISPUTED')", name="ck_extracted_message_verification"),
        )
    if not _has_index(inspector, "extracted_messages", "ix_extracted_messages_extraction_job_id"):
        op.create_index("ix_extracted_messages_extraction_job_id", "extracted_messages", ["extraction_job_id"])
    if not _has_index(inspector, "extracted_messages", "ix_extracted_messages_evidence_record_id"):
        op.create_index("ix_extracted_messages_evidence_record_id", "extracted_messages", ["evidence_record_id"])

    if not inspector.has_table("extraction_corrections"):
        op.create_table(
            "extraction_corrections",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("evidence_record_id", sa.Uuid(as_uuid=True), sa.ForeignKey("evidence_records.id", ondelete="CASCADE"), nullable=False),
            sa.Column("entity_type", sa.String(32), nullable=False),
            sa.Column("entity_id", sa.Uuid(as_uuid=True), nullable=False),
            sa.Column("field_name", sa.String(64), nullable=False),
            sa.Column("original_value", sa.Text(), nullable=True),
            sa.Column("corrected_value", sa.Text(), nullable=True),
            sa.Column("verification_status", sa.String(32), nullable=False, server_default="CORRECTED"),
            sa.Column("rationale", sa.Text(), nullable=True),
            sa.Column("corrected_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("entity_type IN ('ACCOUNT', 'PARTICIPANT', 'MESSAGE', 'SOURCE_METADATA')", name="ck_extraction_correction_entity_type"),
            sa.CheckConstraint("verification_status IN ('VERIFIED', 'CORRECTED', 'DISPUTED')", name="ck_extraction_correction_status"),
        )
    if not _has_index(inspector, "extraction_corrections", "ix_extraction_corrections_evidence_record_id"):
        op.create_index("ix_extraction_corrections_evidence_record_id", "extraction_corrections", ["evidence_record_id"])
    if not _has_index(inspector, "extraction_corrections", "ix_extraction_corrections_entity_id"):
        op.create_index("ix_extraction_corrections_entity_id", "extraction_corrections", ["entity_id"])


def downgrade() -> None:
    op.drop_table("extraction_corrections")
    op.drop_table("extracted_messages")
    op.drop_table("extracted_participants")
    op.drop_table("extracted_accounts")
    op.drop_table("extracted_source_metadata")
    op.drop_table("evidence_extraction_jobs")
