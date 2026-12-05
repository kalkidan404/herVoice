# Document 10 — Evidence Preservation and Verification Workflow

> Related: [README §2 findings, §3.4 statuses](README.md) · [06 Database §4.10–4.18, §8](06-database-schema-and-erd.md) · [07 API §6, §8–10](07-api-specification.md) · [09 OSINT](09-osint-collection-strategy.md) · [11 UI/UX P-R07, P-R09](11-ui-ux-page-and-component-specification.md) · [12 Security](12-security-and-privacy-specification.md) · Tasks EV-01…EV-08, OS-07, SEC-04, SEC-06 ([13](13-development-task-breakdown.md))

> **Not legal advice.** This document describes engineering controls. Whether any output is admissible in an Ethiopian court, or useful to a prosecutor or a platform trust-and-safety team, must be confirmed with Ethiopian legal counsel and the partner organisation (decision **D-02**).

---

## 1. Purpose and principles

The platform turns a piece of public online content into an **evidence record**. An evidence record is a reviewable package that keeps three things apart:

1. **What was captured** (original material) — immutable, hashed, time-stamped, attributed to a capturer.
2. **What a machine thinks** (AI interpretation) — stored separately and always labelled *AI detection — requires human review*.
3. **What a human concluded** (review, notes) — attributed, reasoned and labelled by assertion type.

Principles:

| # | Principle | Control |
|---|-----------|---------|
| P1 | Never alter originals | `content_snapshots` and `stored_files` are append-only (§5) |
| P2 | Never fabricate | Unknown fields stay `null` and are rendered "Not available from source" |
| P3 | Record who, what and when for every step | `audit_logs` + `evidence_status_history` + snapshot `captured_by_*` (§9) |
| P4 | Make tampering detectable | SHA-256 per object, snapshot chain, evidence manifest, audit hash chain (§4) |
| P5 | Respect platform terms and privacy, even when it costs evidence | 30-day YouTube refresh/purge (§6); no automated screenshots of platforms (README §2.8) |
| P6 | Never over-claim | Fixed disclaimers in UI, API and PDF (§11) |

---

## 2. Evidence lifecycle overview

```mermaid
flowchart LR
    subgraph Capture
        A1[Reporter link / upload<br/>REPORTER_SUBMITTED]
        A2[API collection<br/>API_LIVE]
        A3[Manual capture<br/>MANUAL_CAPTURE]
        A4[Demo fixtures<br/>DEMO]
    end
    A1 --> B[content_items + content_snapshots<br/>canonical record hashed]
    A2 --> B
    A3 --> B
    A4 --> B
    B --> C[classify_content job<br/>classifications]
    C -->|abusive & ≥ threshold| D[evidence_records<br/>NEWLY_DETECTED]
    A3 -->|always| E[evidence_records<br/>PENDING_REVIEW]
    A1 -->|investigator creates| E
    D -->|promote 8.12| E
    E -->|claim 8.5| F[UNDER_REVIEW]
    F -->|review 9.1| G{Decision}
    G --> G1[RELEVANT_EVIDENCE]
    G --> G2[REJECTED]
    G --> G3[INCOMPLETE]
    G --> G4[SOURCE_UNAVAILABLE]
    G1 --> H[Report generation<br/>RPT-… PDF + hash]
    B -.daily refresh.-> R[refresh_platform_data<br/>OS-07]
    R -.source gone.-> G4
```

Lifecycle stages and owners:

| Stage | Trigger | Actor | Tables written | Endpoint / job |
|-------|---------|-------|----------------|----------------|
| Capture | Link submitted, scan, or manual entry | Worker or investigator | `collection_jobs`, `public_accounts`, `content_items`, `content_snapshots`, `stored_files` | 5.1, 5.5; `collect_url`, `scan_video_comments` |
| Analyse | Capture with `classify=true` | Worker | `classification_runs`, `classifications` | 7.1; `classify_content` |
| Open record | AI detection, or a human decision | Worker / investigator | `evidence_records`, `evidence_status_history` | auto (EV-03), 8.2, 5.5 |
| Review | Claim | Investigator | `reviews`, `investigation_notes`, `evidence_files`, `evidence_status_history` | 8.5, 8.7, 9.1, 9.4 |
| Verify integrity | On demand, before each report, nightly sample | Investigator / worker | `evidence_records.integrity_*`, `audit_logs` | 8.9 |
| Report | Reviewer request | Investigator | `reports`, `report_items`, `stored_files` | 10.1; `render_report_pdf` |
| Refresh / purge | Daily scheduler | Worker | `content_snapshots` (new or purge), `evidence_status_history` | `refresh_platform_data`, `retention_sweep` |

**Auto-creation rule (EV-03).** A classification creates an evidence record with status `NEWLY_DETECTED` only when all of these hold:

- `predicted_category ≠ NON_ABUSIVE`
- `confidence ≥ system_settings.abuse_threshold` (default 0.5)
- no evidence record already exists for the same `content_item_id`

If the models disagree (`models_agree=false`), the record is still created when **either** model flags abuse. The UI then shows "Models disagree". Recall is preferred at this stage because a human always reviews.

---

## 3. Evidence record state machine

The statuses come from README §3.4. Transitions match API 07 §8–9.

```mermaid
stateDiagram-v2
    [*] --> NEWLY_DETECTED: AI detection (EV-03)
    [*] --> PENDING_REVIEW: manual create (8.2) / manual capture (5.5)
    NEWLY_DETECTED --> PENDING_REVIEW: promote (8.12)
    NEWLY_DETECTED --> UNDER_REVIEW: claim (8.5)
    PENDING_REVIEW --> UNDER_REVIEW: claim (8.5)
    INCOMPLETE --> UNDER_REVIEW: claim (8.5) after info received
    UNDER_REVIEW --> PENDING_REVIEW: release (8.6) / claim expires (4 h)
    UNDER_REVIEW --> RELEVANT_EVIDENCE: review decision (9.1)
    UNDER_REVIEW --> REJECTED: review decision (9.1)
    UNDER_REVIEW --> INCOMPLETE: review decision (9.1) + info request
    UNDER_REVIEW --> SOURCE_UNAVAILABLE: review decision (9.1)
    NEWLY_DETECTED --> SOURCE_UNAVAILABLE: refresh job, source gone (system)
    PENDING_REVIEW --> SOURCE_UNAVAILABLE: refresh job (system)
    INCOMPLETE --> SOURCE_UNAVAILABLE: refresh job (system)
    SOURCE_UNAVAILABLE --> UNDER_REVIEW: claim (8.5) — reviewer decides on captured screenshots
    RELEVANT_EVIDENCE --> [*]
    REJECTED --> [*]
```

Notes:

- `RELEVANT_EVIDENCE` and `REJECTED` are terminal in the MVP.
  - A second opinion is recorded as an extra row in `reviews`. 06 §4.16 allows several reviews per record, but this does **not** change the status.
  - Reopening is a SHOULD feature: an admin-only action that writes a status-history row with a mandatory reason.
- A record that is already `RELEVANT_EVIDENCE` keeps that status when the source later disappears. The refresh job instead records `availability=UNAVAILABLE` on the content item, writes a `SOURCE_DELETED` purge, and adds a status-history note. The reviewer's decision was valid when it was made.
- Every transition writes one `evidence_status_history` row (append-only) and one `audit_logs` row.
- **Rules enforced by `review_service` (EV-04):**
  - `RELEVANT_EVIDENCE` requires: a linked incident; `reviewer_category ≠ NON_ABUSIVE`; and a source check **or** (`source_state_observed ∈ {REMOVED, PRIVATE}` and ≥ 1 `SCREENSHOT` file that is `CLEAN`).
  - Every decision requires `rationale` ≥ 20 characters and `attestation=true`.
  - Only the current claimant (or an admin) can decide.
  - Claims expire after 4 h of inactivity. The expiry job releases the claim and writes a history row with actor `SYSTEM`.

---

## 4. Hashing and canonicalisation (EV-01, EV-02)

### 4.1 Algorithms

| Item | Algorithm | Encoding | Computed when |
|------|-----------|----------|---------------|
| Every binary file (`stored_files.sha256`) | SHA-256 over the exact bytes received, **streamed** in 1 MiB chunks during upload (never buffered whole) | lowercase hex (64 chars) | Upload / raw-response write |
| Capture record (`content_snapshots.canonical_sha256`) | SHA-256 over the **RFC 8785 JSON Canonicalization Scheme (JCS)** serialisation of the capture record (§4.2) | hex | Snapshot creation |
| Snapshot chain (`content_snapshots.chain_sha256`) | `SHA-256( prev.chain_sha256 ‖ canonical_sha256 )`. The first snapshot uses 64 × `0` as `prev`. Concatenation is of the ASCII hex strings | hex | Snapshot creation |
| Evidence manifest (`evidence_records.manifest_sha256`) | SHA-256 over JCS(manifest) (§4.3) | hex | Record creation and every change |
| Report PDF (`reports.pdf_sha256`) | SHA-256 over the final PDF bytes | hex | After rendering |
| Audit log (`audit_logs.entry_hash`) | `SHA-256( prev_hash ‖ JCS(row without entry_hash) )` | hex | Every audit write (SEC-04) |

Implementation details:

- Python `hashlib.sha256`; JCS via the `jcs` (`rfc8785`) package. Do **not** use `json.dumps(sort_keys=True)`, because number and Unicode handling differ from RFC 8785.
- Timestamps inside hashed JSON are ISO 8601 UTC with second precision and a `Z` suffix (e.g. `2026-12-04T19:10:00Z`). Microseconds are truncated before hashing *and* storage, so recomputation matches.
- Text is hashed **exactly as received**. There is no Unicode normalisation, trimming or newline conversion. Ethiopic text is hashed as UTF-8 bytes of the JSON string, which JCS handles.
- **Raw API responses** are stored as their JCS serialisation in the `raw` bucket (`stored_files.purpose = RAW_API_RESPONSE`), so the file hash and the canonical form are the same thing.

### 4.2 Canonical capture record (one per snapshot)

```json
{
  "schema": "sv.capture.v1",
  "snapshot_id": "0193…",
  "content_item_id": "0193…",
  "previous_snapshot_id": null,
  "platform": "youtube",
  "platform_content_id": "UgzABC…",
  "kind": "COMMENT",
  "content_url": "https://www.youtube.com/watch?v=…&lc=UgzABC…",
  "parent_url": "https://www.youtube.com/watch?v=…",
  "author": {
    "platform_account_id": "UC…",
    "username": "@handle",
    "display_name": "…",
    "profile_url": "https://www.youtube.com/channel/UC…"
  },
  "published_at": "2026-11-18T09:02:11Z",
  "published_at_as_displayed": null,
  "captured_at": "2026-12-04T19:10:00Z",
  "captured_by": {"actor_type": "WORKER", "user_id": null, "worker_id": "worker-1"},
  "connector": "youtube@1.0",
  "source_mode": "API_LIVE",
  "text_content": "…exact text…",
  "raw_response_sha256": "…",
  "attached_file_sha256": [],
  "is_demo": false
}
```

Rules:

- Fields the source did not provide are `null`. They are never omitted, so the structure is stable.
- `published_at_as_displayed` is used only for manual capture (e.g. "3 days ago").
- `attached_file_sha256` lists the sorted hashes of screenshots supplied **with** a manual capture (5.5). Screenshots added later go into the manifest, not the capture record.
- The record is rebuilt on demand from the stored columns plus the raw file. It is not stored separately, which avoids keeping two copies that could diverge. Recomputation therefore depends on `text_content` and the raw file still existing (§6).

### 4.3 Evidence manifest

The manifest is the hashed table of contents for one evidence record. `GET /evidence/{id}/manifest` (8.8) returns it.

```json
{
  "schema": "sv.manifest.v1",
  "evidence_id": "0193…",
  "evidence_ref": "EV-2026-Q4M8ZT",
  "incident_reference": "TFG-2026-7K3QX9",
  "content_item_id": "0193…",
  "platform": "youtube",
  "platform_content_id": "UgzABC…",
  "content_url": "…",
  "account": {"id": "0193…", "platform_account_id": "UC…", "username": "@handle"},
  "source_mode": "API_LIVE",
  "snapshots": [
    {"id": "…", "captured_at": "…", "canonical_sha256": "…", "chain_sha256": "…",
     "purged_at": null, "purge_reason": null}
  ],
  "files": [
    {"id": "…", "role": "SCREENSHOT", "sha256": "…", "size_bytes": 482113,
     "mime_type": "image/png", "added_at": "…", "added_by": "user-uuid", "scan_status": "CLEAN"}
  ],
  "classifications": [
    {"id": "…", "run_id": "…", "snapshot_id": "…", "predicted_category": "SEXUAL_HARASSMENT",
     "confidence": "0.820", "created_at": "…", "result_sha256": "…"}
  ],
  "reviews": [
    {"id": "…", "decision": "RELEVANT_EVIDENCE", "reviewer_id": "…", "created_at": "…",
     "rationale_sha256": "…"}
  ],
  "notes": [
    {"id": "…", "assertion_type": "HUMAN_OBSERVATION", "author_id": "…", "created_at": "…",
     "body_sha256": "…", "supersedes_note_id": null}
  ],
  "status_history": [
    {"to_status": "NEWLY_DETECTED", "at": "…"}, {"to_status": "UNDER_REVIEW", "at": "…"}
  ],
  "is_demo": false
}
```

Rules:

- Arrays are sorted by `created_at`/`captured_at`, then by `id`.
- `confidence` is serialised as a **string** with 3 decimals to avoid float canonicalisation ambiguity.
- `result_sha256` = SHA-256 of JCS of the full classification object (as in 07 §7, without `review_status`, which changes).
- `rationale_sha256` and `body_sha256` hash the **plaintext** before field encryption. The encrypted ciphertext changes with key rotation; the plaintext hash does not.
- Files with `scan_status=PENDING` appear with `"scan_status":"PENDING"`. A report cannot be generated while any file is pending.
- The manifest **excludes** generation time and the claim fields, so it is deterministic.
- `manifest_sha256` is recomputed and stored whenever a snapshot, file, classification, review, note or status-history row is added. The previous value is recorded in `audit_logs.metadata.prev_manifest_sha256`, so the evolution of the record is traceable.
- `report_items.manifest_sha256_at_generation` freezes the manifest hash that a given PDF describes.

---

## 5. Storage immutability (EV-02, SEC-04)

| Layer | Hackathon (Docker Compose, MinIO) | Production target |
|-------|-----------------------------------|-------------------|
| Snapshot rows | Trigger blocks UPDATE (except the purge columns, which may only be set to NULL or a reason) and DELETE | Same |
| `evidence_status_history`, `reviews`, `investigation_notes`, `audit_logs` | Triggers block UPDATE/DELETE. Notes are corrected through `supersedes_note_id` | Same, plus a DB role separation: the app role has no `TRIGGER`/`ALTER` rights; migrations run under a separate owner role |
| `stored_files` objects | Private MinIO buckets, server-side encryption. **No object lock**: a host administrator could delete or replace objects. Hash checks would detect replacement but cannot prevent it | S3-compatible storage with **versioning + Object Lock (WORM, compliance or governance mode)** on `evidence`, `raw` and `reports`. Retention period aligned with 06 §8. A separate key (SSE-KMS) |
| Database | Single Postgres container with daily `pg_dump`, encrypted, copied off-host | Managed Postgres, encryption at rest, point-in-time recovery |
| Hash anchoring | None. The audit chain head is shown on the admin page | SHOULD: publish the daily audit-chain head hash and the manifest-root hash to an external witness (an RFC 3161 timestamp authority, or e-mail to the partner organisation). That makes undetected rewriting by a privileged insider impractical |

**Honesty statement for the demo.** In the hackathon deployment, integrity guarantees are *tamper-evident at application level*. They are not *tamper-proof*. Anyone with root on the host could rewrite both the data and the hashes. The UI and the "About" page (P-13) say so, and so does the PDF disclaimer when `deployment_profile=hackathon`.

**Conflict between purge and WORM.** Object Lock prevents deletion, but the platform-policy purge (§6) and deletion requests (doc 12 §7) require it. In production:

- `raw` objects for YouTube are written with a lock period of **≤ 30 days**.
- `evidence` (human screenshots) and `reports` use the longer retention.
- Deletion requests for locked objects use governance-mode bypass by a designated admin, with an audit entry.

Settle this exact configuration with the operator (D-02).

---

## 6. Platform-data purge and `SOURCE_UNAVAILABLE` handling (OS-07, SEC-06, D-04)

### 6.1 Why

The YouTube API Services Developer Policies allow non-authorised API data to be stored "not longer than 30 calendar days". After that it must be **refreshed or deleted**, and stored API data must be kept consistent with current YouTube data (README §5 references). The platform does **not** treat a YouTube API copy as durable evidence.

The durable evidence is the **human capture**: a screenshot taken by the investigator or the reporter, uploaded as a `SCREENSHOT` / `REPORTER_UPLOAD` file. This is decision **D-04 option (a)**. Option (b), written approval from YouTube for extended retention, is pursued post-hackathon through the partner organisation.

Every evidence record whose only original is `API_LIVE` therefore shows a prompt on P-R07: **"Capture a screenshot now — API copies are kept for at most 30 days."**

### 6.2 Refresh cycle

The `refresh_platform_data` job runs daily (scheduler) over snapshots with `refresh_due_at ≤ now() + 2 days`. Each snapshot falls into one of three cases.

**Case 1 — the source still returns the same content.**

- A new snapshot is written with the same text, a new `captured_at`, `text_changed=false` and the chain extended.
- `refresh_due_at` on the new snapshot is set to +29 days.
- The previous snapshot's `text_content` and raw file are **purged** with `purge_reason=PLATFORM_POLICY_30D`, because only the current copy may be retained under the refresh model.

**Case 2 — the source returns changed content (edited comment).**

- A new snapshot is written with `text_changed=true`.
- The previous text is purged as in Case 1.
- The evidence record gets a status-history note "Source content changed on refresh". The canonical hash of the old snapshot proves what had been captured, although the old text is no longer stored.
- The reviewer is notified.

**Case 3 — the source is gone (404, comment deleted, comments disabled, video private or removed, or channel terminated).**

- `content_items.availability = UNAVAILABLE`.
- The latest snapshot's `text_content` and `raw_file_id` are purged with `purge_reason=SOURCE_DELETED`.
- The evidence record moves to `SOURCE_UNAVAILABLE` when its status is `NEWLY_DETECTED`, `PENDING_REVIEW` or `INCOMPLETE`. A `RELEVANT_EVIDENCE` record keeps its status and gets a history note.
- Records still in `NEWLY_DETECTED` with no human file attached are also scheduled for removal under the 7-day non-abusive/unreviewed sweep (doc 12 §7).

If the API errors (quota or 5xx), the snapshot is retried the next day. Purging is never triggered by an API *error*, only by an authoritative "not found" or "forbidden" response. However, a snapshot older than 30 days is purged regardless of retry state (`PLATFORM_POLICY_30D`), so the policy is never breached because of an outage.

### 6.3 Kept vs purged

| Element | Kept after purge? |
|---------|-------------------|
| `content_snapshots` row: ids, `captured_at`, `connector`, `canonical_sha256`, `chain_sha256`, `purged_at`, `purge_reason` | **Kept** |
| `content_snapshots.text_content` | Purged (set NULL) |
| Raw API JSON object + `stored_files` object | Object deleted; the row keeps `sha256` and `deleted_at` |
| `content_items` identifiers, URLs, `published_at` | Kept while the evidence record exists. These are identifiers needed to locate the source, not content |
| `public_accounts` row | Kept while referenced by live evidence. Statistics-type `public_metadata` (e.g. subscriber counts) is **dropped at 30 days** |
| Classifications (AI output, `indicators[].text` excerpts) | `indicators[].text` is purged together with the snapshot, keeping offsets only. Labels and scores are kept (our own derived data; see doc 09 for the derived-data caveat) |
| Human screenshots, reviews, notes | **Kept** (our own records, governed by 06 §8 retention) |

### 6.4 How integrity verification reports purged items

`POST /evidence/{id}/verify-integrity` (8.9) marks a purged snapshot `"result":"PURGED"`, with the date and reason. This is **not** `FAIL`. The overall result is `PASS` when every non-purged item matches, the chain links verify (chain hashes do not need the text), and the manifest hash matches. The PDF prints: *"Original platform text purged on 2027-01-03 under PLATFORM_POLICY_30D; capture hash retained: 9f2c…"*.

---

## 7. External archiving (EV-06, SHOULD, admin only)

The Internet Archive's Save Page Now 2 (SPN2) API can create a public, third-party capture of a URL. It is **off by default** and gated by the permission `evidence.archive_external` (admin only) through `POST /evidence/{id}/archive-external` (8.10).

Risks:

- **It republishes the abuse.** A Wayback capture is public and indexable. It can amplify harassment and re-expose the targeted woman (her name, photo or video page may be in the capture).
- **It can capture more than intended**: the whole video page, other commenters, or the victim's own content.
- **It is irreversible in practice.** Removal requires a request to the Internet Archive.
- **It is cross-border**: data goes to a US organisation.

Preconditions enforced by the endpoint:

1. Status is `RELEVANT_EVIDENCE`.
2. The incident is a `PUBLIC_REPORT` and the reporter gave explicit consent. Consent is recorded as an `investigation_notes` row (`assertion_type=HUMAN_OBSERVATION`, text "Reporter consented to public archiving on …") referenced in the request body as `consent_note_id`. For `INVESTIGATOR_INITIATED` incidents with no reachable target, external archiving is refused.
3. The admin enters a reason (≥ 20 characters).
4. The URL is the narrowest possible (the comment permalink, not a channel page).

Result handling:

- The SPN2 job ID and the returned `web.archive.org` URL are stored in `evidence_records.external_archive_url`.
- The JSON receipt from SPN2 is stored as a file with role `ARCHIVE_RECEIPT` (purpose `EXTERNAL_ARCHIVE_RECEIPT`), hashed and added to the manifest.
- Failures are recorded with no retry storm (max 2 attempts).

---

## 8. PDF evidence report specification (EV-07)

**Renderer:** WeasyPrint from Jinja2 HTML templates in `backend/app/reports/templates/`, `template_version` (e.g. `rpt-v1`).

**Fonts:** Noto Sans Ethiopic (Amharic, Tigrinya and Afaan Oromo in Ethiopic, if any) and Noto Sans (Latin), embedded as files bundled in the image. A DejaVu Sans Mono fallback is used for hashes. Every report renders a font self-test string from the template test (TST-02) so that missing glyphs (□) are caught.

**Page:** A4 portrait, 18 mm margins, body 10.5 pt, headings 14/12 pt.

**Header (every page):** "SafeVoice — Evidence report — CONFIDENTIAL".

**Footer (every page):** `RPT-2026-1B9XKC · Page n of N · Generated 2026-12-04 20:43 UTC (23:43 EAT)`, plus the line *"Verify this file's SHA-256 at /reports/verify."*

**Why the PDF's own hash is not printed in it.** A file cannot contain its own SHA-256: adding the hash changes the bytes and therefore the hash. Instead:

- the API returns `pdf_sha256` (10.3), and the UI shows it next to the download;
- anyone holding the file can upload it, or its hash, to `POST /reports/verify` (10.5).

The integrity appendix *does* print the hashes of everything the report describes.

**Demo marking:** if `reports.is_demo=true`, a diagonal "DEMONSTRATION — SYNTHETIC DATA" watermark appears on every page, and the cover states it in red. Demo and real evidence can never be mixed (10.1 validation).

### 8.1 Section order

| # | Section | Content |
|---|---------|---------|
| 0 | **Cover** | Report ref, incident reference, generation time (UTC + EAT), generated by (display name, organisation), template version, number of evidence items, demo watermark if applicable, "CONFIDENTIAL — contains sensitive personal data" |
| 1 | **Important notices** (fixed text, not editable) | (a) *"AI classifications in this report are automated detections intended to assist human reviewers. They are not findings of fact, legal conclusions, or determinations that any person committed an offence."* (b) *"Account information identifies a platform account as published by the platform. It does not identify the person who operates the account."* (c) *"SHA-256 hashes show whether stored copies have changed since capture. A matching hash does not by itself establish authenticity, authorship, or legal admissibility."* (d) Legend of the four assertion types (§10). (e) For the hackathon profile: the tamper-evident (not tamper-proof) storage statement (§5) |
| 2 | **Incident identification** | Reference, source (`PUBLIC_REPORT`/`INVESTIGATOR_INITIATED`), incident status, platform(s), reporter-stated abuse type (labelled **ALLEGATION**), incident date (+ "approximate" flag), reporter's description (labelled **ALLEGATION**). **Reporter contact details are never included** when `redact_reporter_contact=true` (default). Including them requires an admin and is audited |
| 3 | **Summary table** | One row per evidence item: EV ref, platform, account username, published, collected, reviewer decision, reviewer category, AI category (in grey, labelled "AI") |
| 4…n | **One section per evidence record**, each starting on a new page | See §8.2 |
| A | **Integrity appendix** | For each evidence item: `manifest_sha256_at_generation`, every snapshot `canonical_sha256` + `chain_sha256` + purge status, every file `sha256` + size + MIME type, the last integrity verification result and time. The verification is **re-run automatically** before rendering; a `FAIL` aborts the report with an error |
| B | **Chain-of-custody log** | Chronological table built from `audit_logs` + `evidence_status_history` + snapshot `captured_by` (§9): time (UTC), actor (display name, or "System: worker-1", or "Anonymous reporter"), action, object. Content text is excluded |
| C | **Methodology note** | Collection method per `source_mode` (e.g. "YouTube Data API v3 `comments.list`, connector youtube@1.0"), the AI models and versions from `classification_runs`, the known limitations (doc 08 evaluation figures with their date) |

### 8.2 Per-evidence section layout

1. **Header band:** EV ref · status pill (verification status) · source-mode badge (e.g. "Official API" or "Manual capture — not API-verified").
2. **Source information:** platform, content kind, `content_url`, `parent_url`, platform content ID, collection job ID, connector.
3. **Public account information** (box): platform, username, display name, platform account ID, profile URL, account creation date (if the API provided it), first seen. Fixed caption: *"This identifies a platform account, not a person."*
4. **Original content (verbatim).** The exact `text_content` in a bordered box, in the original script, without translation or correction.
   - If it was purged: *"Original platform text not retained: purged on {date} under {purge_reason}. Capture hash: {canonical_sha256}. See screenshots below."*
   - An optional reviewer translation may follow. It is labelled **HUMAN_OBSERVATION – translation by {reviewer}** and never merged into the verbatim box.
5. **Timestamps table:** Published (as reported by the platform), Collected (`captured_at` of the first snapshot), Last refreshed, Reviewed (`reviews.created_at`). Each in UTC and EAT (UTC+3). Missing values print "Not available from source".
6. **Screenshots** (`include_screenshots`): each image scaled to the page width, with a caption giving role, who added it, when, and its SHA-256 (truncated to 16 chars + "…"; the full hash is in Appendix A). Images use the EXIF-stripped derivative; the hash shown is that of the **original** file, with a note "display copy: metadata removed".
7. **AI analysis** (`include_ai_analysis`). Visually separated: grey background, a robot-free plain heading "AI DETECTION — NOT A FINDING". Contents: predicted category, model score (with "not a calibrated probability"), context flags, indicators (spans highlighted in a quoted copy), explanation, limitations, models and versions, agreement flag, partial flag.
8. **Human review:** each review gives decision, reviewer category, agrees with AI (yes/no), source state observed and when the source was checked, rationale (verbatim), reviewer name, organisation, and time.
9. **Notes** (`include_notes`, only `include_in_report=true`), **grouped by `assertion_type`** in the fixed order `ESTABLISHED_FACT` (with its `basis`), `HUMAN_OBSERVATION`, `ALLEGATION`, `AI_DETECTION`. Superseded notes are omitted; their replacement shows "revised".
10. **Verification status** box: current evidence status, last integrity verification result and time, `manifest_sha256` (full).

The report is stored in the `reports` bucket, hashed (`reports.pdf_sha256`), and downloaded only through a presigned 60-second URL (10.4, audited `report.download`).

---

## 9. Chain-of-custody model

Custody is reconstructed from three append-only sources. No separate "custody table" is needed:

| Question | Source |
|----------|--------|
| Who or what captured the original, when, and how? | `content_snapshots.captured_at`, `captured_by_actor`, `captured_by_user_id`, `connector`, plus `collection_jobs` (`requested_by`, `source_mode`, `api_units_used`) |
| Who added files? | `evidence_files.added_by`, `added_at` + `stored_files.uploaded_by_*` |
| Who viewed, downloaded, verified or exported? | `audit_logs` actions: `evidence.view`, `content.view`, `account.view`, `file.download`, `evidence.verify_integrity`, `report.generate`, `report.download`, `evidence.archive_external` |
| Who changed status, and why? | `evidence_status_history` (+ `reviews`) |
| What did the AI do? | `classification_runs` (models, prompt version, `triggered_by`) + `classifications` |
| Has anything been altered? | Hash chain on `audit_logs` (15.2) + snapshot chain + manifest hash (8.9) |

`audit_logs.metadata` holds IDs and hashes only, never content (doc 12 §8). Custody entries in Appendix B are filtered to the evidence record, its content item, its files and its reports.

---

## 10. The four assertion types — how they stay separate

| Type | Produced by | Storage | UI treatment (doc 11) | PDF treatment |
|------|-------------|---------|------------------------|---------------|
| `ALLEGATION` | Reporter's description and abuse type; info-request replies | `incidents.description_enc`, `abuse_type_reported`, `info_requests.response_text_enc`; notes typed ALLEGATION | `AssertionTypeTag` amber "Allegation"; quoted style | Labelled "ALLEGATION — reporter's account" |
| `AI_DETECTION` | Models | `classifications` | `AIDetectionPanel`, grey, with the fixed label | Grey box "AI DETECTION — NOT A FINDING" |
| `HUMAN_OBSERVATION` | Reviewer | `reviews`, notes | Blue tag "Reviewer observation", with author and time | Section 8, notes group |
| `ESTABLISHED_FACT` | Reviewer, with a documented `basis` (e.g. "Platform confirmed removal by e-mail ref …", "Court record no. …") | notes with `basis` required (DB CHECK) | Green tag "Established fact" + basis shown | First notes group, basis printed |

Rules:

- An AI output can never be promoted to `ESTABLISHED_FACT`.
- A reviewer agreeing with the AI creates a `HUMAN_OBSERVATION`, not a fact.
- "The account belongs to person X" can only ever be an `ESTABLISHED_FACT`, with a basis from an authorised legal process. The UI shows an extra confirmation stating this requirement before saving such a note (doc 12 §3).

---

## 11. What the system must never claim

| Never say | Say instead |
|-----------|-------------|
| "Offender", "perpetrator", "abuser" about an account | "Account associated with the content" |
| "This account is [person]" | "Platform account `@handle` (ID UC…)" |
| "Verified harassment" (based on AI) | "AI detection — requires human review" |
| "Proven / authentic / admissible" | "Stored copy unchanged since capture (hash match)" |
| "Probability 82%" | "Model score 0.82 (not a calibrated probability)" |
| "Deleted by the platform" | "Not retrievable at {time} (API response: not found)" — the cause is unknown |
| "Live monitoring" for demo data | "DEMONSTRATION DATA — not real" |

These strings live in a single `copy/claims.ts` / `reports/claims.py` constants file. TST-02 includes a grep test that fails the build if the forbidden words appear in templates.

---

## 12. Integrity verification procedure

**On demand (8.9), before every report (automatic), and nightly for a 5% random sample plus every record changed that day:**

1. Load the evidence record and all referenced snapshots, files, classifications, reviews, notes and history.
2. For each non-purged snapshot: rebuild the canonical capture record (§4.2), compute SHA-256, and compare with `canonical_sha256`.
3. For each snapshot (purged or not): recompute `chain_sha256` from `previous.chain_sha256 ‖ canonical_sha256` and compare.
4. For each file not deleted: stream the object from storage, compute SHA-256, and compare with `stored_files.sha256`. A missing object that has no `deleted_at` → `FAIL`.
5. Rebuild the manifest (§4.3), compute its hash, and compare with `manifest_sha256`.
6. Write `integrity_last_verified_at` and `integrity_last_result`, and the audit entry `evidence.verify_integrity` with the result and the counts.
7. On `FAIL`: send an `INTEGRITY_FAIL` notification to all admins, block report generation for the record, and show a red banner on P-R07. Admins follow the incident response plan (doc 12 §14).

**Report verification (10.5):** hash the uploaded PDF and look up `reports.pdf_sha256`. The result is `match=true` with the report ref and date, or `false`. This confirms only that the file is unchanged since issue. It does not validate the content's truth.

---

## 13. Reviewer workflow and checklist

```mermaid
sequenceDiagram
    participant Rv as Reviewer
    participant UI as P-R07 Evidence detail
    participant API as FastAPI
    Rv->>UI: Open from review queue (P-R06)
    UI->>API: POST /evidence/{id}/claim (8.5)
    Rv->>UI: Read original material panel FIRST (AI panel collapsed by default)
    Rv->>UI: Click "Open original source"
    UI->>API: POST /content-items/{id}/source-check (6.3) → opens URL in new tab (noopener, noreferrer)
    Rv->>Rv: Compare live source with snapshot; take screenshot with OS tool
    Rv->>UI: Upload screenshot (8.7)
    Rv->>UI: Expand AI panel, compare with own judgement
    Rv->>UI: Add notes (9.4) with assertion types
    Rv->>UI: Submit review form (9.1) with attestation
    UI->>API: Status → decision; manifest re-hashed
```

**Reviewer checklist** (rendered as a checklist inside the `ReviewForm`; items 1–5 must be ticked before submitting):

1. ☐ I read the original content in full, including the parent context (video title, the comment it replies to).
2. ☐ I opened the original source, or recorded why I could not (`source_state_observed`).
3. ☐ I captured a screenshot that shows the content, the account name and handle, the timestamp as displayed, and the URL bar or permalink. I uploaded it.
4. ☐ I considered context: quotation, a victim describing their experience, educational discussion, satire, legitimate criticism, disagreement (README §3.5 context flags).
5. ☐ My rationale states *why* this is or is not relevant, without speculation about who operates the account.
6. ☐ (If relevant) The record is linked to an incident.
7. ☐ (If the language is not one I read fluently) I flagged "needs native-speaker review" in a note instead of deciding.

**Source-check guidance:**

- Use a dedicated browser profile that is **not logged in** to a personal social account, so the reviewer sees what the public sees and does not reveal their identity to the account holder (no likes, follows or comments). Never interact with the content or the account.
- If the content is visible only when logged in, record `source_state_observed=PRIVATE`. Do not use personal accounts to access it.
- Record the time of the check in EAT in the note. The API records UTC automatically.
- Screenshots: full window, unedited. Do not crop out timestamps or URLs. Upload the original file; the platform makes its own redacted display copy.
- Never download the victim's own content (photos, videos) unless it is needed and the reporter consented. Record why in a note.

---

## 14. Legal-admissibility caveats and the Ethiopian context

- Hash values, timestamps and audit logs strengthen **integrity and provenance claims**. Courts generally also look at authentication by a witness, the reliability of the system, and the lawfulness of how evidence was obtained. This platform cannot guarantee any of that.
- Ethiopian procedure on electronic evidence is set by statute and court practice. The Computer Crime Proclamation contains provisions on the handling of digital evidence. **Article-level requirements (e.g. who may collect, certification of electronic records, and whether privately collected screenshots are accepted) must be verified with Ethiopian counsel** before the platform markets its reports as court-ready. Until then, reports are described as *"documentation to support a complaint to a platform, a legal-aid organisation, or the authorities."*
- Abuse categories in the platform are a **social-research and safety taxonomy**. They are **not** the legal definitions in the Hate Speech and Disinformation Prevention and Suppression Proclamation No. 1185/2020 or the Criminal Code. The reports must not say content "constitutes hate speech under Proclamation 1185/2020" (doc 12 §11).
- Reports contain personal data about reporters, targets and account holders. Sharing them with third parties (police, platforms) requires a lawful basis under Proclamation No. 1321/2024 and the survivor's informed consent, except where the law compels disclosure. Doc 12 §11–12 sets out the release process.
- A recommended partner workflow: legal aid organisations (e.g. EWLA — see the resource directory) receive the report from the investigator and decide on legal steps. The platform does not file complaints itself.


---

## 12. Live Screen Recording Preservation & Integrity Distinction

- **Original Recording:** Stored in private `recordings` object storage; server-side SHA-256 computed upon finalization. Never overwritten by OCR, compression, or redaction.
- **Derivative Artifacts:** Extracted frames (`extracted_frames`) and OCR transcripts (`ocr_transcripts`) are derivatives linked to `session_id` and `original_sha256`. Each extracted frame has its own `frame_seq`, `timestamp_ms`, `extraction_reason`, and `sha256`.
- **Integrity vs. Authenticity Distinction:** A server-generated SHA-256 hash proves that the stored recording or frame file has not changed since hashing. It does **not** independently prove that the original screen content was genuine, unmanipulated prior to ingestion, or legally admissible. All UI panels and PDF reports state this limitation explicitly.
- **Chain of Custody Events:** Audit logs record `recording.start`, `recording.pause`, `recording.resume`, `recording.stop`, `recording.chunk_upload`, `recording.finalize`, `recording.frames_extracted`, `recording.ocr_completed`, `recording.transcript_reviewed`, `recording.ai_analyzed`, and `recording.media_accessed`.
