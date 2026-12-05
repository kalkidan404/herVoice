# Document 7 — API Specification

> Related: [05 Architecture](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [03 Functional requirements](03-functional-requirements.md) · [11 UI/UX](11-ui-ux-page-and-component-specification.md) · [12 Security](12-security-and-privacy-specification.md) · [13 Tasks](13-development-task-breakdown.md)

**Base path:** `/api/v1`  
**Format:** JSON over HTTPS, except binary upload/download and server-sent events.  
**Contract rule:** this document is the API source of truth. Generate OpenAPI from FastAPI, compare it in CI with the contract tests, and generate the TypeScript client from the resulting schema.

## 1. Global conventions

### 1.1 Request and response conventions

- JSON uses `snake_case` field names.
- IDs are UUIDs unless the field is explicitly a public opaque reference.
- Timestamps are ISO 8601 UTC strings.
- Pagination uses `limit` (default 25, maximum 100) and opaque `cursor`.
- List responses return `{ "items": [], "next_cursor": null }`.
- Mutating requests accept `Idempotency-Key` where retry could create duplicate work.
- Unknown request fields are rejected (`Pydantic extra="forbid"`).
- Do not return internal database errors, stack traces, object keys, secrets or raw provider responses.

### 1.2 Standard error envelope

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request could not be processed.",
    "request_id": "opaque-request-id",
    "details": []
  }
}
```

`details` contains safe field-level validation hints only. Error messages must not disclose whether a protected incident, account or evidence record exists.

### 1.3 Common status codes

| Code | Meaning |
|---|---|
| 200 | Successful read or update |
| 201 | Resource created |
| 202 | Accepted for asynchronous processing |
| 204 | Successful operation with no body |
| 400 | Invalid state transition or malformed request |
| 401 | Authentication required |
| 403 | Authenticated but permission denied (use 404 for protected object lookups where existence must be concealed) |
| 404 | Not found or intentionally concealed |
| 409 | Conflict / idempotency conflict |
| 413 | Upload too large |
| 415 | Unsupported media type |
| 422 | Schema validation failure |
| 429 | Rate limit / quota policy |
| 500 | Generic internal error |
| 503 | Required dependency unavailable |

### 1.4 Security headers and request metadata

- Cookie-authenticated writes require CSRF token validation.
- Every request receives a server-generated request ID.
- `Origin` is validated for browser writes.
- Restricted endpoints require a valid server-side session, completed MFA and the named permission.
- Sensitive actions include an audit event in the same transaction where practical.
- Never put PII, tracking secrets, evidence content or credentials in URL query parameters.

## 2. Authentication and staff administration

All staff endpoints are restricted.

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/auth/login` | public | Verify credentials; begin MFA challenge |
| POST | `/auth/mfa/verify` | public + challenge token | Complete TOTP/recovery verification |
| POST | `/auth/logout` | authenticated | Revoke current session |
| GET | `/auth/me` | authenticated | Current staff profile and permissions |
| POST | `/auth/password/change` | authenticated | Change password |
| POST | `/auth/mfa/enrol` | authenticated | Begin MFA enrollment |
| POST | `/auth/mfa/confirm` | authenticated | Confirm MFA enrollment |
| POST | `/auth/mfa/disable` | `user.manage` or self-service reauthentication policy | Disable only under approved policy |
| POST | `/admin/users/invitations` | `user.manage` | Invite staff |
| GET | `/admin/users` | `user.manage` | List staff |
| PATCH | `/admin/users/{user_id}` | `user.manage` | Activate/deactivate or update profile |
| GET | `/admin/roles` | `role.manage` | List roles and permissions |
| PUT | `/admin/users/{user_id}/roles` | `role.manage` | Replace role grants |

Login must not reveal whether an email address exists. After password verification, return a short-lived challenge token that cannot call other APIs. TOTP replay is rejected. Session IDs rotate after MFA and are stored hashed server-side.

## 3. Public content APIs

Public endpoints return only `PUBLISHED` content, with verified-case and current-resource constraints applied in the query layer.

| Method | Path | Purpose |
|---|---|---|
| GET | `/public/home` | Homepage stats and featured content |
| GET | `/public/topics` | Topic index |
| GET | `/public/topics/{slug}` | Topic detail |
| GET | `/public/stories` | Published verified case studies/research patterns |
| GET | `/public/stories/{slug}` | Case study detail and sources |
| GET | `/public/guides` | Guide index |
| GET | `/public/guides/{slug}` | Guide detail |
| GET | `/public/resources` | Verified resource directory with safe filters |
| GET | `/public/resources/{resource_key}` | Public resource detail |
| GET | `/public/assistant/status` | Availability and supported locales |
| POST | `/public/assistant/query` | Non-streaming assistant query |
| POST | `/public/assistant/stream` | SSE assistant response, if enabled |

Public content responses include `slug`, `title`, `locale`, `last_reviewed_at`, content fields and source metadata. Do not return draft status, internal editorial notes, restricted IDs or CMS audit metadata.

## 4. Incident reporting and tracking

### 4.1 Submit report

`POST /reports` — public, rate-limited, anti-bot and consent checks required.

Request fields:
- `incident_type`
- `description`
- `reporter_is_target` (nullable)
- `consent_contact`
- `consent_evidence_review`
- `consent_disclosure` (must default false)
- `contact_name` and `contact_value` (optional, only if contact consent is true)
- `mode` is server-assigned; clients cannot set `REAL` or `DEMO`.

Response (201):
```json
{
  "public_ref": "opaque-reference",
  "tracking_code": "one-time-secret-shown-once",
  "status": "RECEIVED",
  "message": "Save the tracking code securely. It cannot be displayed again."
}
```
The tracking code is never logged or stored in plaintext. The response must use `Cache-Control: no-store`.

### 4.2 File upload

| Method | Path | Purpose |
|---|---|---|
| POST | `/reports/{public_ref}/uploads` | Create a quarantined upload slot |
| PUT | `/reports/{public_ref}/uploads/{upload_id}` | Upload binary content |
| GET | `/reports/{public_ref}/uploads/{upload_id}/status` | Return scan/processing status |

Validate actual magic bytes, file size, MIME allowlist and image dimensions. Strip EXIF from display derivatives. The original is private and access-controlled. Malware scanner failure leaves the file quarantined.

### 4.3 Tracking

`POST /reports/track` request:
```json
{ "public_ref": "opaque-reference", "tracking_code": "secret" }
```
Response returns only `status`, `last_updated_at` and a safe generic message. It does not return incident type, description, reviewer identity, account details, evidence, notes or internal status history. Unknown reference and wrong code produce indistinguishable responses and comparable timing.

### 4.4 Deletion request

`POST /reports/deletion-requests` accepts reference + tracking code + request confirmation. The public response is generic. Staff process the request through restricted routes. The deletion workflow must follow doc 06 §8 and doc 12 §7.

### 4.5 Staff incident endpoints

| Method | Path | Permission |
|---|---|---|
| GET | `/incidents` | `incident.read` |
| GET | `/incidents/{incident_id}` | `incident.read` |
| PATCH | `/incidents/{incident_id}` | `incident.manage` |
| POST | `/incidents/{incident_id}/assign` | `incident.manage` |
| POST | `/incidents/{incident_id}/request-info` | `incident.manage` |
| POST | `/incidents/{incident_id}/contact/reveal` | `incident.contact.reveal` |
| GET | `/incidents/{incident_id}/files` | `incident.read` |
| GET | `/incidents/{incident_id}/files/{file_id}` | `evidence.read` |

Contact reveal is a separate explicit action with reason capture and audit. Do not include contact fields in the normal incident detail response.

## 5. OSINT collection and content extraction

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/collection/jobs` | `collection.manage` | Create scoped job |
| GET | `/collection/jobs` | `collection.manage` | List jobs |
| GET | `/collection/jobs/{job_id}` | `collection.manage` | Job status |
| POST | `/collection/jobs/{job_id}/cancel` | `collection.manage` | Cancel queued/running job |
| GET | `/content-items` | `content.read_restricted` | Filter collected content |
| GET | `/content-items/{content_id}` | `content.read_restricted` | Content detail |
| GET | `/content-items/{content_id}/snapshots` | `evidence.read` | Snapshot history |
| GET | `/accounts` | `account.read` | Exact-match account lookup only |
| GET | `/accounts/{account_id}` | `account.read` | Account panel |
| GET | `/accounts/{account_id}/content` | `content.read_restricted` | Content collected within this system |

Collection request fields: `platform`, `target_type`, `target_url`, `scope` and optional `incident_id`. Reject unsupported platform/target combinations. The server validates the URL and derives a bounded scope; callers cannot supply arbitrary query expressions or request platform-wide monitoring.

The account endpoint returns only platform-provided, allowlisted public metadata. It must never return a real-world identity, private contact detail, IP address, device identifier, inferred cross-platform match or follower graph.

## 6. Classification APIs

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/classifications/run` | `classification.read` + internal job authorization | Queue classification for selected content IDs |
| GET | `/classifications/{classification_id}` | `classification.read` | Read stored result |
| POST | `/classifications/preview` | authenticated, permission policy | Ad-hoc preview; input is not stored |

Every result contains `category`, `context_flags`, `model_score`, `indicators`, `explanation`, `limitations`, `model_version`, `taxonomy_version`, `fusion_version` and a fixed disclaimer:

> AI detection — requires human review. Not a finding of wrongdoing.

`/classifications/preview` accepts only bounded text, warns users not to paste personal data and must not persist request content or include it in logs. Restricted-data LLM calls are blocked unless `llm_enabled_restricted=true` and the applicable approval gate is recorded.

## 7. Human review and evidence

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/review/queue` | `review.manage` | Review queue |
| POST | `/review/{evidence_ref}/claim` | `review.manage` | Claim item |
| POST | `/review/{evidence_ref}/release` | `review.manage` | Release claim |
| POST | `/review/{evidence_ref}/decision` | `review.manage` | Human decision with rationale/attestation |
| POST | `/review/{evidence_ref}/notes` | `review.manage` | Add assertion-typed note |
| GET | `/evidence/{evidence_ref}` | `evidence.read` | Evidence detail |
| GET | `/evidence/{evidence_ref}/integrity` | `evidence.read` | Verify snapshot/manifest/chain |
| POST | `/evidence/{evidence_ref}/integrity/verify` | `evidence.read` | Queue full verification |
| POST | `/evidence/{evidence_ref}/files` | `evidence.read` | Attach reviewer capture |
| GET | `/evidence/{evidence_ref}/files/{file_id}` | `evidence.read` | Short-lived authorized file access |

A decision requires `decision`, `rationale` and `attestation_text`. `agrees_with_ai` is optional and used for evaluation only. AI cannot submit a decision or change evidence status. Every state transition creates `evidence_status_history` and an audit event.

## 8. Evidence reports

| Method | Path | Permission |
|---|---|---|
| POST | `/reports/evidence` | `report.manage` + `evidence.export` |
| GET | `/reports/evidence` | `evidence.export` |
| GET | `/reports/evidence/{report_ref}` | `evidence.export` |
| POST | `/reports/evidence/{report_ref}/verify` | `evidence.export` |
| GET | `/reports/evidence/{report_ref}/download` | `evidence.export` |

Report generation is asynchronous. The request selects evidence references; server-side validation ensures all records belong to the same mode. PDFs include source attribution, collection/capture timestamps, hashes, chain-of-custody events, human review status, assertion-type distinctions, limitations and the required account-not-person disclaimer. Demo reports have a visible `DEMO — SYNTHETIC DATA` watermark.

## 9. Administration, CMS and audit

| Method | Path | Permission |
|---|---|---|
| GET/PATCH | `/admin/settings` | `settings.manage` |
| GET/POST/PATCH | `/admin/content/topics` | `cms.manage` |
| GET/POST/PATCH | `/admin/content/guides` | `cms.manage` |
| GET/POST/PATCH | `/admin/content/stories` | `case_study.manage` |
| GET/POST/PATCH | `/admin/content/resources` | `resource.manage` |
| GET | `/admin/audit` | `audit.read` |
| POST | `/admin/audit/verify` | `audit.read` |
| GET | `/admin/deletion-requests` | `retention.manage` |
| POST | `/admin/deletion-requests/{id}/decision` | `retention.manage` |
| POST | `/admin/jobs/retention-sweep` | `retention.manage` |

CMS publish operations enforce the content rules in doc 06. Resource publication checks verification date; case-study publication requires `VERIFIED` fact-check status and source metadata.

## 10. Assistant streaming event contract

If SSE is enabled, event types are:
- `meta`: request ID, locale and retrieval mode only.
- `token`: generated text fragment.
- `citation`: public source title, slug and section.
- `suggested_resource`: public resource key and label.
- `error`: safe error code and optional public-content fallback.

Never stream internal prompts, retrieved restricted content, PII, model chain-of-thought or provider diagnostics. If generation fails, return a list of retrieved “Relevant pages” rather than fabricate an answer.

## 11. Rate limits and abuse controls

Exact thresholds are configured server-side and tested. Baseline:
- Login: 5 failed attempts per account/IP window, then progressive lockout.
- Report creation: strict per-IP HMAC and session limits; anti-bot verification.
- Tracking: 5 attempts/minute per IP; escalating block for brute force.
- Assistant: bounded requests/minute and daily budget.
- Collection: per-user concurrent job cap, per-platform daily quota and max 2,000 comments for the MVP YouTube video scan.
- Upload: bounded file count, size and total bytes per report.

Return `429` with a safe retry hint. Never disclose internal quota credentials.

## 12. API acceptance criteria

- [ ] Every endpoint has a request/response schema and documented permission.
- [ ] OpenAPI paths, field names, status codes and error codes match this document.
- [ ] No public endpoint returns restricted incident, account or evidence data.
- [ ] Every restricted route has a server-side permission dependency.
- [ ] Tracking responses do not reveal incident existence or details.
- [ ] No secrets or sensitive values appear in URLs or logs.
- [ ] Collection rejects unapproved platforms, URLs and scopes.
- [ ] AI endpoints cannot alter review/evidence decisions.
- [ ] Reports reject mixed `DEMO` and `REAL` evidence.
- [ ] TypeScript client is generated from OpenAPI and checked in CI.


---

## 13. Continuous Screen Recording & Automated Evidence Capture APIs

All recording endpoints are restricted and enforce `require_permission(...)`, session + MFA, and CSRF on writes.

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/recordings/sessions` | `evidence.read` | Create a recording session (requires `authorization_confirmed: true`) |
| GET | `/recordings/sessions` | `evidence.read` | List recording sessions |
| GET | `/recordings/sessions/{session_id}` | `evidence.read` | Retrieve recording session metadata, counts, and status |
| PATCH | `/recordings/sessions/{session_id}/state` | `evidence.read` | Transition recording state (`RECORDING`, `PAUSED`, `CANCELLED`, `FAILED`, etc.) and duration |
| POST | `/recordings/sessions/{session_id}/chunks` | `evidence.read` | Upload ordered recording chunk (`sequence_no`, `Idempotency-Key`, binary body) |
| POST | `/recordings/sessions/{session_id}/finalize` | `evidence.read` | Finalize recording, compute server-side SHA-256, link evidence record, enqueue frame/OCR processing |
| GET | `/recordings/sessions/{session_id}/media` | `evidence.read` | Stream/download original recording (audit-logged) |
| POST | `/recordings/sessions/{session_id}/bookmarks` | `evidence.read` | Create a timestamped moment bookmark |
| GET | `/recordings/sessions/{session_id}/frames` | `evidence.read` | List extracted frames with timestamps and SHA-256 hashes |
| GET | `/recordings/sessions/{session_id}/frames/{frame_id}/image` | `evidence.read` | Retrieve extracted frame image |
| GET | `/recordings/sessions/{session_id}/transcript` | `evidence.read` | Retrieve OCR transcript and entries |
| PATCH | `/recordings/sessions/{session_id}/transcript/entries/{entry_id}` | `review.manage` | Save human-corrected `reviewed_text` without altering `raw_ocr_text` |
| POST | `/recordings/sessions/{session_id}/analyze` | `classification.read` | Submit selected transcript entries to AI classification pipeline |
