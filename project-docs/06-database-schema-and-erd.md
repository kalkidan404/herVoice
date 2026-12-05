# Document 6 — Database Schema and ERD

> Related: [05 Architecture](05-system-architecture.md) · [07 API](07-api-specification.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [09 OSINT](09-osint-collection-strategy.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [12 Security](12-security-and-privacy-specification.md) · [13 Tasks](13-development-task-breakdown.md)

**Status:** canonical logical schema for the MVP. Implement the schema through versioned migrations. Do not silently rename tables, fields, enums or permission keys; update all dependent contracts and tests together if an approved change is required.

## 1. Database principles

1. PostgreSQL is the system of record. pgvector is used only for the approved public RAG corpus.
2. Use UUID primary keys unless an explicitly public opaque reference is required.
3. Store timestamps as `timestamptz` in UTC. Render local time in the UI.
4. Use foreign keys, `CHECK` constraints and unique indexes to enforce invariants at the database boundary.
5. Use soft deletion only where a retention rule explicitly requires a tombstone. Sensitive payloads must be purged on schedule.
6. Evidence snapshots, evidence status history and audit logs are append-only.
7. Sensitive fields marked **🔒** are encrypted using the application field-encryption service (AES-256-GCM); store key version and nonce with ciphertext. Never use deterministic encryption for searchable PII.
8. Raw platform responses are restricted and short-lived. Do not use them as a substitute for normalized fields.
9. `DEMO` and any future real-data mode must be distinguishable and must never be mixed in one evidence report.
10. Never add a real-person identity field to `public_accounts`.

## 2. ERD

```mermaid
erDiagram
  users ||--o{ user_roles : has
  roles ||--o{ user_roles : grants
  roles ||--o{ role_permissions : contains
  permissions ||--o{ role_permissions : assigned
  incidents ||--o{ incident_files : attaches
  incidents ||--o{ incident_status_history : tracks
  incidents ||--o{ collection_jobs : may_start
  collection_jobs ||--o{ content_items : discovers
  public_accounts ||--o{ content_items : authors
  content_items ||--o{ content_snapshots : snapshots
  content_items ||--o{ classifications : receives
  incidents ||--o{ evidence_records : groups
  content_items ||--o{ evidence_records : referenced_by
  evidence_records ||--o{ evidence_files : includes
  evidence_records ||--o{ evidence_status_history : changes
  evidence_records ||--o{ reviews : reviewed
  reviews ||--o{ reviewer_notes : documents
  evidence_records ||--o{ report_evidence : appears_in
  evidence_reports ||--o{ report_evidence : contains
  users ||--o{ audit_logs : performs
  education_topics ||--o{ content_embeddings : embeds
  safety_guides ||--o{ content_embeddings : embeds
  resources ||--o{ content_embeddings : embeds
  case_studies ||--o{ content_embeddings : embeds
```

## 3. Identity, roles and permissions

### 3.1 `users`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid PK | generated |
| `email_norm` | citext UNIQUE | required for staff; normalized |
| `display_name` | varchar(120) | required |
| `password_hash` | text | Argon2id hash only |
| `is_active` | boolean | default true |
| `must_change_password` | boolean | default false |
| `mfa_enabled` | boolean | default false |
| `mfa_secret_enc` 🔒 | bytea nullable | encrypted TOTP secret |
| `created_at`, `updated_at`, `last_login_at` | timestamptz | UTC |
| `invited_by` | uuid FK users | nullable |

No public self-registration for staff. Accounts are invitation-only and must follow doc 12 vetting requirements.

### 3.2 `roles`, `permissions`, `user_roles`, `role_permissions`

- `roles(id, key UNIQUE, name, description, is_system, created_at)`
- `permissions(id, key UNIQUE, description, created_at)`
- `user_roles(user_id FK, role_id FK, granted_by FK users, granted_at, PRIMARY KEY(user_id, role_id))`
- `role_permissions(role_id FK, permission_id FK, PRIMARY KEY(role_id, permission_id))`

Seed roles: `investigator`, `admin`. Seed permission catalogue from the matrix below. Never infer permission from frontend visibility.

### 3.3 Permission catalogue

| Permission key | Intended use |
|---|---|
| `incident.read` | Read assigned/authorized incident records |
| `incident.manage` | Change incident workflow status and assignment |
| `incident.contact.reveal` | Reveal encrypted reporter contact details; every reveal audited |
| `evidence.read` | View evidence metadata and authorized file previews |
| `evidence.export` | Generate/download evidence reports and authorized files |
| `content.read_restricted` | Read restricted collected content |
| `account.read` | Read platform-account metadata (not a real-world identity) |
| `classification.read` | Read AI classification output and limitations |
| `review.manage` | Claim, release and submit human reviews |
| `collection.manage` | Create/cancel scoped collection jobs |
| `audit.read` | Read audit log and integrity verification results |
| `settings.manage` | Manage system settings and feature flags |
| `user.manage` | Invite, deactivate and manage staff accounts |
| `role.manage` | Manage role grants and permission assignments |
| `cms.manage` | Manage public educational content |
| `case_study.manage` | Manage case studies and sources |
| `resource.manage` | Manage support resources |
| `retention.manage` | Manage deletion requests and retention operations |
| `report.manage` | Generate and verify evidence reports |

The admin role may receive all permissions. The investigator role receives only operational permissions needed for collection, review and reports; it does not receive `user.manage`, `role.manage`, `settings.manage`, `retention.manage` or `audit.read` by default. Any role change must be explicit and tested.

## 4. Core operational tables

### 4.1 `incidents`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid PK | internal |
| `public_ref` | varchar(24) UNIQUE | cryptographically random, non-sequential |
| `mode` | enum | `DEMO`, `REAL` |
| `status` | enum | `RECEIVED`, `TRIAGE`, `IN_REVIEW`, `INFO_REQUESTED`, `CLOSED`, `DELETION_PENDING`, `DELETED` |
| `incident_type` | varchar(80) | controlled vocabulary from FR |
| `description_enc` 🔒 | bytea | encrypted report narrative |
| `reporter_is_target` | boolean nullable | self-reported; not inferred |
| `consent_contact` | boolean | explicit |
| `consent_evidence_review` | boolean | explicit |
| `consent_disclosure` | boolean | false by default |
| `contact_name_enc`, `contact_value_enc` 🔒 | bytea nullable | separately encrypted |
| `tracking_secret_hash` | text | Argon2id/HMAC-derived secret verifier; never plaintext |
| `assigned_to` | uuid FK users nullable | |
| `created_at`, `updated_at` | timestamptz | |
| `retention_due_at` | timestamptz | set by policy |
| `deleted_at` | timestamptz nullable | tombstone only |

`public_ref` is not a secret. Tracking requires both the reference and secret code. Public tracking returns only an approved coarse status.

### 4.2 `incident_files`

`id`, `incident_id`, `object_key`, `original_name_enc` 🔒, `media_type_detected`, `size_bytes`, `sha256`, `scan_status` (`QUARANTINED`, `CLEAN`, `INFECTED`, `SCAN_ERROR`), `processing_status`, `created_at`, `purged_at`.

Do not serve quarantined or infected files. Store sanitized display derivatives separately from originals; originals remain restricted.

### 4.3 `incident_status_history`

Append-only: `id`, `incident_id`, `from_status`, `to_status`, `changed_by` nullable for system action, `reason_code`, `created_at`. Database trigger rejects UPDATE/DELETE.

### 4.4 `collection_jobs`

`id`, `incident_id` nullable, `mode`, `platform`, `target_type`, `target_url`, `scope_json`, `status`, `requested_by`, `started_at`, `finished_at`, `attempt_count`, `error_code`, `error_detail_redacted`, `quota_units`, `created_at`.

Allowed statuses: `QUEUED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`, `QUOTA_EXCEEDED`, `SOURCE_UNAVAILABLE`. `scope_json` must validate against the platform-specific allowlist in doc 09.

### 4.5 `public_accounts`

`id`, `platform`, `platform_account_id`, `username`, `profile_url`, `public_metadata_json`, `metadata_source`, `first_seen_at`, `last_seen_at`, `created_at`.

Unique constraint: `(platform, platform_account_id)` where account ID exists; otherwise use a carefully normalized platform+username key only where the platform API does not provide an ID. `public_metadata_json` must be allowlisted by doc 09. There is intentionally no legal name, phone, email, address, IP, device ID or inferred identity column.

### 4.6 `content_items`

`id`, `collection_job_id` FK, `public_account_id` FK nullable, `platform`, `platform_content_id`, `content_type`, `canonical_url`, `published_at` nullable, `collected_at`, `language_code` nullable, `text_content` nullable, `text_purged_at` nullable, `missing_fields` jsonb default `[]`, `source_unavailable` boolean default false, `mode`, `created_at`.

Unique where available: `(platform, platform_content_id)`. Store null for fields not returned by the platform. Never fabricate or infer unsupported metadata.

### 4.7 `content_snapshots`

`id`, `content_item_id`, `snapshot_version`, `canonical_payload` jsonb, `canonical_sha256`, `previous_snapshot_hash` nullable, `snapshot_chain_hash`, `captured_at`, `captured_by` nullable, `source_response_ref` nullable, `mode`.

Immutable. A new capture creates a new row. A database trigger rejects UPDATE/DELETE. `canonical_payload` excludes fields forbidden by doc 09 and should not duplicate raw API JSON indefinitely.

### 4.8 `classifications`

`id`, `content_item_id`, `model_version`, `taxonomy_version`, `fusion_version`, `category`, `context_flags` jsonb, `model_score` numeric(6,5), `encoder_score` nullable, `llm_label` nullable, `indicators` jsonb, `explanation` text, `limitations` jsonb, `language_code`, `created_at`, `mode`.

`model_score` is not labelled as a probability unless separately calibrated and approved. Classifications are append-only/versioned; they never change evidence status or reviewer decisions.

### 4.9 `evidence_records`

`id`, `incident_id` nullable, `content_item_id` nullable, `snapshot_id` nullable, `evidence_ref` UNIQUE, `status` enum (`PENDING_REVIEW`, `RELEVANT_EVIDENCE`, `NOT_RELEVANT`, `INSUFFICIENT_CONTEXT`, `SOURCE_UNAVAILABLE`, `REJECTED`), `created_by`, `created_at`, `updated_at`, `mode`.

At least one source relation or attached file is required. Status is changed only by an authorized human review or an explicitly documented system lifecycle event such as source unavailability.

### 4.10 `evidence_files`

`id`, `evidence_record_id`, `object_key`, `file_role` (`ORIGINAL`, `DERIVATIVE`, `SCREENSHOT`, `REPORT_ATTACHMENT`), `media_type`, `size_bytes`, `sha256`, `uploaded_by`, `created_at`, `purged_at`. Original object keys are immutable.

### 4.11 `evidence_status_history`

Append-only: `id`, `evidence_record_id`, `from_status`, `to_status`, `review_id` nullable, `changed_by`, `reason_code`, `created_at`. UPDATE/DELETE forbidden by trigger.

### 4.12 `reviews`

`id`, `evidence_record_id`, `reviewer_id`, `decision`, `rationale`, `attestation_text`, `agrees_with_ai` nullable, `reviewer_category` nullable, `reviewed_at`, `mode`.

A review decision must be attributable to an authenticated user. The decision and rationale are stored separately from model output. A review is not a legal determination.

### 4.13 `reviewer_notes`

`id`, `review_id`, `author_id`, `assertion_type` enum (`OBSERVATION`, `INFERENCE`, `ESTABLISHED_FACT`, `UNVERIFIED_CLAIM`), `body_enc` 🔒, `basis`, `created_at`. Notes are immutable; corrections are new notes referencing the prior note.

### 4.14 `evidence_reports` and `report_evidence`

`evidence_reports`: `id`, `report_ref` UNIQUE, `incident_id` nullable, `generated_by`, `mode`, `template_version`, `pdf_object_key`, `pdf_sha256`, `manifest_sha256`, `created_at`, `verified_at` nullable.

`report_evidence`: `report_id`, `evidence_record_id`, `snapshot_id`, `position`, composite primary key. Reports are immutable artefacts; regeneration creates a new report.

## 5. Public content tables

### 5.1 `education_topics`

`id`, `topic_key` UNIQUE, `slug` UNIQUE, `title`, `summary`, `body_sections` jsonb, `content_warning` nullable, `sources` jsonb, `locale`, `status` (`DRAFT`, `PUBLISHED`, `ARCHIVED`), `last_reviewed_at`, `published_at`, `created_at`, `updated_at`.

Seed exactly the 10 topic keys defined in the project content inventory. Each page contains the nine required sections defined by doc 03/doc 11. Do not invent keys during implementation.

### 5.2 `safety_guides`

`id`, `guide_key` UNIQUE, `slug` UNIQUE, `title`, `platform` nullable, `steps` jsonb, `content_warning` nullable, `sources` jsonb, `locale`, `status`, `last_reviewed_at`, `published_at`, `created_at`, `updated_at`.

Seed the 10 guide keys defined in the project content inventory. Unpublished guides may appear as “coming soon” but must not be represented as complete instructions.

### 5.3 `case_studies`

`id`, `slug` UNIQUE, `title`, `country`, `case_kind` enum (`DOCUMENTED_CASE`, `RESEARCH_PATTERN`), `background_md`, `what_happened_md`, `tfgbv_types` jsonb, `platforms` jsonb, `impact_md`, `response_outcome_md`, `lessons_md`, `prevention_md`, `fact_check_status` enum (`DRAFT`, `IN_REVIEW`, `VERIFIED`), `sources` jsonb, `locale`, `status`, `last_reviewed_at`, `published_at`, `created_at`, `updated_at`.

Only `fact_check_status=VERIFIED` and `status=PUBLISHED` records are publicly served. Survivor-contributed stories are out of MVP scope. Research-pattern content must be labelled as such and must not imply an individual case.

### 5.4 `case_study_sources`

`id`, `case_study_id`, `publisher`, `title`, `source_url`, `published_date` nullable, `accessed_date`, `source_type`, `notes`, `created_at`. Published case pages display source publisher, date and accessed date.

### 5.5 `resources`

`id`, `resource_key` UNIQUE, `name`, `description`, `resource_type`, `area`, `phone_public` nullable, `website_url` nullable, `availability_notes`, `verified_at`, `verification_source`, `emergency_priority` boolean, `locale`, `status`, `created_at`, `updated_at`.

Only resources verified within the previous 12 months may be shown as currently verified. Never expose shelter coordinates or confidential location details.

### 5.6 `home_stats`

`id`, `stat_key` UNIQUE, `label`, `value`, `unit`, `source_url`, `source_publisher`, `source_date`, `accessed_date`, `is_active`, `updated_at`. Public statistics require a visible source and must not be fabricated.

### 5.7 `content_embeddings`

`id`, `source_table`, `source_id`, `locale`, `chunk_index`, `chunk_text`, `embedding` vector, `embedding_model`, `source_updated_at`, `created_at`.

Allowed `source_table` values: `education_topics`, `safety_guides`, `resources`, `case_studies`. Enforce the RAG corpus rule: only published content, and case-study embeddings exclude survivor-specific detail. Rebuild embeddings when the source version changes.

## 6. Platform and system operations

### 6.1 `platform_quotas`

`id`, `platform`, `quota_name`, `window_start`, `window_end`, `units_used`, `units_limit`, `updated_at`. No API secrets in this table.

### 6.2 `system_settings`

`key` primary key, `value_json`, `updated_by`, `updated_at`. Feature flags include `x_connector_enabled`, `llm_enabled_restricted`, `external_archive_enabled`, and safe operational thresholds. Sensitive secrets do not belong here.

### 6.3 `deletion_requests`

`id`, `incident_id`, `request_token_hash`, `status`, `requested_at`, `reviewed_by`, `completed_at`, `decision_reason`. Public requests must not reveal incident existence to an unauthenticated party.

### 6.4 `audit_logs`

`id`, `sequence_no`, `actor_user_id` nullable, `actor_type`, `action`, `object_type`, `object_ref`, `request_id`, `ip_hmac` nullable, `metadata_redacted` jsonb, `previous_hash`, `event_hash`, `created_at`.

Append-only. The event hash is computed over canonical event fields plus `previous_hash`. Never include raw sensitive values in metadata. Every sensitive read, export, role change, deletion, collection action and review decision is audited.

### 6.5 `jobs`

If the implementation uses a generic job table, it must include `id`, `job_type`, `payload_json`, `status`, `attempt_count`, `max_attempts`, `run_after`, `locked_at`, `locked_by`, `last_error_code`, `created_at`, `updated_at`. Job types are allowlisted; payloads contain IDs and bounded options, not secrets or large source payloads.

## 7. Data classification

| Class | Data examples | Required control |
|---|---|---|
| S3 — highly sensitive | Reporter contact, report narrative, info-request replies, note bodies, MFA secrets, original evidence, raw API JSON, report PDFs | AES-256-GCM field encryption or private encrypted object storage; audited access |
| S2 — allegation-linked | Platform account metadata, snapshots, classifications, evidence status, audit chain | RBAC, database encryption at rest, audited views |
| S1 — internal | Job metadata, quotas, settings, aggregate metrics | Authenticated staff access |
| S0 — public | Published topics, guides, verified case studies, verified resources | Public read; CMS write restricted |

S2/S3 data must never appear in logs, analytics, URLs, query strings, notifications, browser local storage or the public assistant.

## 8. Retention schedule

The retention policy must be implemented by `retention_sweep`, tested with a simulated clock and aligned with doc 12 §7. The following are MVP defaults pending partner/legal approval:

| Data | Retention rule | Expiry action |
|---|---|---|
| Unsubmitted upload/quarantine | 24 hours | Delete object and metadata |
| Infected upload | Delete immediately after scan result is safely recorded, unless security investigation requires a documented hold | Purge object |
| Raw platform API response | Maximum 30 days | Purge raw response; retain permitted derived fields |
| Platform content text/snapshot | Refresh at least every 30 days; if source is unavailable, purge platform-derived text as specified in doc 10 | Preserve integrity metadata and `SOURCE_UNAVAILABLE` state |
| Reporter contact | Until case closure + approved retention interval; never indefinite by default | Cryptographic erasure/key destruction or field purge |
| Incident narrative and attachments | Policy-defined case retention; requires D-02/D-03 approval before real data | Purge payloads and files; retain minimal lawful tombstone |
| Audit logs | 12 months minimum for demo; production interval requires controller approval | Archive/purge per approved schedule |
| Public content | While published and editorially current | Archive/unpublish; preserve source history |
| Model outputs | Retain only while source-derived retention permits; purge excerpts with source text | Keep labels/scores only if approved |

Do not interpret this table as authorization to retain real survivor information. Production retention periods must be approved by the data controller and Ethiopian counsel.

## 9. Indexes and constraints

Minimum indexes:
- `users(email_norm)` unique; `user_roles(user_id, role_id)` unique.
- `incidents(public_ref)` unique; `(status, created_at)`; `(assigned_to, status)`.
- `collection_jobs(status, created_at)`; `(platform, created_at)`.
- `public_accounts(platform, platform_account_id)`; normalized username lookup scoped to platform.
- `content_items(platform, platform_content_id)` unique where ID exists; `(public_account_id, collected_at)`; `(published_at)`.
- `content_snapshots(content_item_id, snapshot_version)` unique; `canonical_sha256`.
- `classifications(content_item_id, created_at)`; `(category, created_at)`.
- `evidence_records(evidence_ref)` unique; `(incident_id, status)`.
- `evidence_status_history(evidence_record_id, created_at)`.
- `reviews(evidence_record_id, reviewed_at)`.
- `audit_logs(sequence_no)` unique; `(created_at)`; `(actor_user_id, created_at)`; `event_hash`.
- Public content `(status, locale, slug)` and `content_embeddings` vector index appropriate to chosen pgvector distance operator.

Required constraints:
- `size_bytes >= 0`; scores in `[0,1]`; valid enum values.
- `published_at IS NOT NULL` when status is `PUBLISHED`.
- `verified_at IS NOT NULL` for resources published as verified.
- `fact_check_status='VERIFIED'` for publicly published case studies.
- Evidence record must reference at least one content snapshot or evidence file.
- No `DEMO` evidence report may include a `REAL` record, and vice versa.
- Append-only triggers on `content_snapshots`, `evidence_status_history`, `audit_logs`, `reviews` and immutable report records.
- Prevent removal/demotion of the last active administrator.

## 10. Migration and seed rules

- Use Alembic migrations with explicit upgrade and downgrade functions.
- Migrations must be deterministic and safe on an empty database.
- Seed roles, permissions, topic keys, guide keys and demo fixtures through versioned seed scripts.
- Never seed real survivor reports, real allegations or personal data.
- Public content seeds must include source metadata and editorial review status.
- `DB-xx` tests introspect table names, columns, enums, constraints, indexes, triggers and foreign keys against this document.
- A downgrade may remove newly created schema objects but must not silently destroy user data; destructive migrations require a separate reviewed migration.

## 11. Database acceptance criteria

- [ ] All tables and fields described here exist with matching names and types.
- [ ] Foreign keys, unique constraints, checks and indexes are present.
- [ ] Sensitive fields use the encryption service and key-version metadata.
- [ ] Append-only triggers reject mutation of snapshots, review records, status history and audit logs.
- [ ] RAG corpus excludes web content, incident data and unpublished rows.
- [ ] Public API cannot query restricted tables.
- [ ] Retention jobs purge payloads/files and leave only approved minimal integrity metadata.
- [ ] Demo and real records cannot be combined in a report.
- [ ] Schema introspection tests fail on undocumented drift.


---

## 12. Continuous Screen Recording & Automated Extraction Tables

### 12.1 `recording_sessions`
| Column | Type | Rules |
|---|---|---|
| `id` | uuid PK | generated |
| `session_ref` | varchar(32) UNIQUE | e.g. `REC-...` |
| `incident_id` | uuid FK incidents nullable | associated case/incident |
| `evidence_record_id` | uuid FK evidence_records nullable | linked on finalization |
| `user_id` | uuid FK users | initiating authorized user |
| `mode` | enum | `DEMO`, `REAL` |
| `capture_source_type` | varchar(32) nullable | `monitor`, `window`, `browser`, `unknown` |
| `status` | enum | `READY`, `REQUESTING_PERMISSION`, `RECORDING`, `PAUSED`, `UPLOADING`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED` |
| `upload_status` | varchar(32) | `PENDING`, `UPLOADING`, `FINALIZED`, `FAILED` |
| `processing_status` | varchar(32) | `PENDING`, `EXTRACTING_FRAMES`, `RUNNING_OCR`, `COMPLETED`, `FAILED` |
| `authorization_confirmed` | boolean | must be `true` before recording starts |
| `duration_ms` | integer | `>= 0` |
| `mime_type` | varchar(120) nullable | browser MediaRecorder MIME |
| `original_object_key` | text nullable | immutable key in `recordings` bucket |
| `original_sha256` | varchar(64) nullable | server-side SHA-256 on finalization |
| `total_bytes` | bigint | `>= 0` |
| `started_at`, `ended_at`, `created_at`, `updated_at` | timestamptz | UTC |

### 12.2 `recording_chunks`
`id` uuid PK, `session_id` FK `recording_sessions`, `sequence_no` integer (`>= 0`), `object_key` text, `size_bytes` bigint, `sha256` varchar(64), `idempotency_key` varchar(128) nullable, `uploaded_at` timestamptz. Unique constraint `(session_id, sequence_no)`.

### 12.3 `recording_bookmarks`
`id` uuid PK, `session_id` FK `recording_sessions`, `timestamp_ms` integer (`>= 0`), `label` varchar(200), `created_by` FK `users`, `created_at` timestamptz.

### 12.4 `extracted_frames`
`id` uuid PK, `session_id` FK `recording_sessions`, `frame_seq` integer, `timestamp_ms` integer, `object_key` text, `sha256` varchar(64), `extraction_reason` varchar(32) (`INTERVAL`, `SCENE_CHANGE`, `BOOKMARK`), `processing_status` varchar(32), `extracted_at` timestamptz.

### 12.5 `ocr_transcripts` & `transcript_entries`
- `ocr_transcripts`: `id` uuid PK, `session_id` FK `recording_sessions` UNIQUE, `language_hint` varchar(16) nullable, `ocr_engine` varchar(64), `status` varchar(32), `created_at`, `updated_at`.
- `transcript_entries`: `id` uuid PK, `transcript_id` FK `ocr_transcripts`, `frame_id` FK `extracted_frames` nullable, `sequence_no` integer, `timestamp_ms` integer, `sender_name` varchar(200) nullable, `visible_timestamp` varchar(120) nullable, `platform_indicator` varchar(64) nullable, `raw_ocr_text` text, `reviewed_text` text nullable, `confidence` numeric(4,3) nullable, `is_uncertain` boolean default false, `reviewed_by` FK `users` nullable, `reviewed_at` timestamptz nullable, `created_at` timestamptz.
