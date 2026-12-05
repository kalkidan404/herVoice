# Document 16 — Testing and Deployment Plan

> Related: [04 NFRs](04-non-functional-requirements.md) · [05 Architecture](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [09 OSINT](09-osint-collection-strategy.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [12 Security](12-security-and-privacy-specification.md) · [13 Tasks](13-development-task-breakdown.md) · [14 MVP](14-mvp-scope-and-prioritization.md) · [15 Antigravity](15-antigravity-implementation-instructions.md) · [17 Roadmap](17-project-roadmap.md)

## 1. Testing objectives

Testing must demonstrate that the platform:
1. completes the seven-step investigation workflow in doc 14 without fabricating source data;
2. protects reporters, account holders and staff from unauthorized disclosure;
3. preserves evidence integrity and makes tampering detectable;
4. keeps AI advisory and human review mandatory;
5. serves only approved public content to anonymous users and the assistant;
6. handles provider, model, storage and scanner failures safely;
7. can be deployed reproducibly and restored from backup.

A green test suite is necessary, not sufficient, for production readiness. Real-data processing remains blocked until D-02/D-03 and the legal/security gates are resolved.

## 2. Test strategy and levels

| Level | Scope | Examples | Required in CI |
|---|---|---|---|
| Static checks | Formatting, lint, typing, dependency/security scans | Ruff, mypy/pyright as selected, ESLint, TypeScript | Yes |
| Unit | Pure business rules | URL validation, canonicalization, score fusion, retention calculations | Yes |
| Component | UI states and accessibility | Empty/loading/error/permission states, form validation | Yes |
| Integration | API + database + object store + scanner | Report intake, upload quarantine, RBAC, evidence lifecycle | Yes |
| Contract | OpenAPI, generated client, provider fixtures | Paths, fields, status/error codes, YouTube response mapping | Yes |
| E2E | Complete user journeys | Report → collection → classification → review → report | Yes |
| Security | Auth, access control, abuse, data leakage | IDOR, CSRF, lockout, tracking brute force, upload abuse | Yes |
| AI evaluation | Quality, bias and safety | Gold set, contrast set, language slices, emergency filter | Yes for reproducible evaluation |
| Performance | Latency, concurrency and resource bounds | Public pages, paginated dashboard, 2,000-comment job | Release gate |
| Manual acceptance | Human review of UX, content, evidence and demo | Trauma-informed copy, screen-reader and PDF inspection | Release gate |

## 3. Test environments and data

### 3.1 Environments

- **Local development:** synthetic fixtures only; Compose dependencies.
- **CI:** ephemeral database/object store and fake external providers; no production keys.
- **Demo/staging:** team-generated content, synthetic incidents, labelled demo accounts and test API keys where available.
- **Production:** not part of hackathon acceptance. Requires separate deployment approval, controller/partner, legal review, security sign-off and operational procedures.

### 3.2 Data rules

- Never copy real survivor reports, contact details, intimate images or real allegations into local, CI or demo environments.
- Fixtures must be synthetic or explicitly approved, redacted provider response examples.
- Provider fixtures must reflect actual documented API response shapes. Do not invent unsupported fields.
- Use a dedicated test bucket and database. Do not point test jobs at production storage.
- Test logs are scanned for emails, phone numbers, tokens, tracking codes and report text.
- Demo records carry `mode=DEMO` and visible labels/watermarks.

## 4. CI pipeline and merge gates

Recommended pipeline order:

1. secret scan (`gitleaks`);
2. backend formatting/lint/type checks;
3. frontend lint/type checks;
4. unit tests;
5. database migration up/down and schema introspection;
6. backend integration tests;
7. OpenAPI contract comparison and generated TypeScript client check;
8. frontend component tests and axe checks;
9. E2E smoke suite;
10. dependency and container vulnerability scan;
11. build images and attach test artefacts.

A pull request cannot merge when any required gate fails. The default branch is protected; require at least one human review. Security-sensitive code requires a reviewer other than the author. CI must not use live platform API credentials except in a separately approved, manually triggered smoke test.

## 5. Required test suites

### 5.1 Database and migrations

- Empty database can migrate to head.
- Migrations can downgrade one version in a disposable test database.
- Schema introspection checks all doc 06 tables, columns, enums, constraints, indexes and triggers.
- Append-only tables reject UPDATE/DELETE.
- Sensitive fields are ciphertext at rest.
- Foreign keys and mode-separation constraints work.
- Retention sweeps use a simulated clock and cover every policy row.

### 5.2 Authentication and authorization

- Wrong password produces generic error.
- Lockout and progressive delay are enforced.
- MFA challenge cannot access protected APIs before completion.
- TOTP replay is rejected.
- Session rotates after MFA; logout revokes it.
- CSRF and invalid Origin writes fail.
- Every restricted endpoint is tested against every role/permission combination.
- IDOR attempts return 404 where object existence must be concealed.
- Deactivating a user revokes active sessions.
- Last active administrator cannot be removed or demoted.

### 5.3 Public report and tracking

- Valid anonymous report creates one incident and returns a one-time code.
- Tracking code is not stored or logged in plaintext.
- Wrong reference/code combinations have indistinguishable responses.
- Tracking reveals only coarse status.
- Rate limiting blocks repeated tracking guesses.
- Consent defaults are privacy-protective; disclosure consent is false by default.
- Contact reveal is separate, permission-gated and audited.
- Deletion request is authenticated with tracking secret and handled through the retention workflow.

### 5.4 Upload security

- MIME spoofing is rejected by magic-byte validation.
- Oversized files, decompression bombs and malformed images are rejected.
- EXIF is stripped from derivatives.
- Malware detection blocks release.
- ClamAV unavailable leaves object quarantined.
- Original and derivative hashes are separately recorded.
- Object URLs are short-lived and require authorized access.
- Filenames are sanitized and encrypted where required.

### 5.5 OSINT connector

- Unsupported domains/platforms are rejected.
- YouTube request uses only approved API parts and field allowlists.
- `commentsDisabled`, 403, 404 and `quotaExceeded` map to defined states.
- Missing fields remain null and are listed in `missing_fields`.
- Comment cap is 2,000 for the MVP.
- Pagination and retry are bounded.
- Duplicate content IDs do not create duplicate content items.
- Provider schema drift fails closed.
- X connector remains unavailable while its feature flag is false.
- Manual capture is explicitly labelled and includes collector, URL and timestamp.

### 5.6 Evidence and audit integrity

- Canonical JSON is deterministic across key ordering and whitespace.
- SHA-256 golden vectors match.
- Snapshot chain detects modified payloads and reordered snapshots.
- Manifest hash detects missing/changed files.
- Audit chain detects event alteration/deletion.
- Evidence state machine rejects illegal transitions.
- AI service cannot set `RELEVANT_EVIDENCE` or `REJECTED`.
- Purged source content is reported as purged/unavailable, not as a failed hash or fabricated reconstruction.
- PDF verification checks report hash, manifest and evidence references.

### 5.7 AI quality and safety

- Gold evaluation set is versioned and reproducible.
- Metrics include precision, recall, F1 and confusion matrix by category.
- Report language and class imbalance; do not report accuracy alone.
- Contrast set includes victim testimony, quoted abuse, journalism, satire, counterspeech, educational content, threats and direct harassment.
- Context flags are evaluated separately.
- Amharic performance is not claimed without reviewed data and native-speaker assessment.
- Model score is not described as probability unless calibrated and validated.
- Every output includes limitations and the fixed human-review disclaimer.
- Emergency mode returns fixed reviewed content without LLM invocation.
- Restricted LLM gate is tested: when disabled, no restricted content is sent to provider.
- Assistant retrieval cannot access incidents, snapshots, accounts, reviewer notes or unpublished content.
- Assistant conversation content is not persisted.

### 5.8 Frontend and accessibility

- Every page has loading, empty, error and permission-denied states where applicable.
- Keyboard-only navigation is possible.
- Focus indicators are visible and focus is managed in dialogs.
- Form labels and error messages are programmatically associated.
- Color contrast is checked against doc 11 tokens.
- Screen-reader names do not rely on icons alone.
- Reduced-motion preference is respected.
- Mobile layout works at narrow widths and under low bandwidth.
- Sensitive pages avoid browser local storage and unnecessary third-party analytics.
- Manual accessibility review complements automated axe tests.

### 5.9 PDF and report verification

- PDF contains required section order from doc 10.
- Ethiopic font renders correctly where Amharic text is included.
- Account-not-person disclaimer is present.
- Evidence source, collection time, capture time, reviewer decision, hashes and limitations are visible.
- Demo watermark is visible on every page.
- No reporter contact details appear unless explicit authorized disclosure is required and approved.
- Report cannot combine DEMO and REAL evidence.
- Uploaded PDF verification reports matching, mismatch, missing artefact or unsupported format without overstating authenticity.

## 6. Performance and reliability tests

MVP targets (initial engineering targets; revise only with measured evidence):
- Public content page p95 server response under 1.5 seconds on demo hardware.
- Restricted dashboard list p95 under 2 seconds for 10,000 synthetic records with pagination.
- API health endpoint under 300 ms under normal local load.
- Upload size limits enforced before expensive processing.
- Worker processes at least one 2,000-comment fixture without unbounded memory growth.
- Jobs recover from worker restart without duplicate evidence records.
- Database backup completes and a restore is successfully verified once.

Do not claim production-scale capacity from a small local benchmark. Record hardware, dataset size, concurrency and test conditions with every performance result.

## 7. Deployment checklist

### 7.1 Demo deployment

- [ ] Dedicated demo environment and database.
- [ ] Only synthetic data.
- [ ] `.env` populated from secure local secret store.
- [ ] Caddy is the only public ingress.
- [ ] PostgreSQL, object storage and ClamAV are private.
- [ ] Admin and investigator accounts use MFA.
- [ ] Demo banner and PDF watermark enabled.
- [ ] Optional connectors/LLM flags set deliberately.
- [ ] Backups created and one restore tested.
- [ ] Logs reviewed for sensitive values.
- [ ] End-to-end demo path rehearsed.
- [ ] Rollback procedure and owner assigned.

### 7.2 Production go-live gates — not satisfied by hackathon completion

- [ ] D-02 operating partner/data controller formally confirmed.
- [ ] D-03 real-data processing basis, consent and retention approved.
- [ ] Ethiopian legal counsel reviews applicable legal obligations and disclosure process.
- [ ] Security threat model and penetration test completed.
- [ ] Staff vetting, training, code of conduct and offboarding process active.
- [ ] Incident response and survivor-safety escalation procedure staffed.
- [ ] Data-subject access/correction/deletion procedures operational.
- [ ] Backup encryption, restore drills, key rotation and disaster recovery tested.
- [ ] Platform API terms and quotas rechecked.
- [ ] Monitoring, on-call ownership and support process defined.
- [ ] Independent accessibility review completed.
- [ ] Data processing agreements and cross-border transfer review completed where applicable.

## 8. Backup, restore and recovery

- Database backups must be encrypted and stored separately from the host.
- Object-store backups must preserve object versions/metadata and checksums.
- Encryption keys must be backed up separately under controlled access; losing keys can make encrypted data unrecoverable.
- Backup access is audited.
- Restore procedure: provision clean environment → restore DB → restore object store → validate object hashes → run schema checks → verify audit/evidence chains → perform smoke tests.
- Record restore date, operator, backup identifiers, duration, failures and verification results.
- A backup is not considered valid until a restore has succeeded.

## 9. Release and rollback

A release requires:
- all MUST task acceptance criteria in doc 13;
- all MUST items in doc 14;
- all CI gates green;
- no unresolved critical/high security finding;
- evidence integrity and end-to-end tests green;
- a human-reviewed demo script and safe synthetic data.

Rollback:
1. Stop new collection/report jobs.
2. Preserve logs and audit events.
3. Deploy last known good application image.
4. Do not downgrade destructive database migrations automatically.
5. Reconcile queued jobs and idempotency state.
6. Verify database and evidence integrity.
7. Record incident and communicate status to team.

## 10. Demo acceptance checklist

- [ ] Public home page explains TFGBV and cites visible sources.
- [ ] Education, case study, guide and support pages load.
- [ ] Assistant answers from public corpus with citations.
- [ ] Emergency prompt triggers fixed emergency card without LLM call.
- [ ] Anonymous synthetic report can be submitted.
- [ ] Tracking code works and reveals only coarse status.
- [ ] Staff login requires MFA.
- [ ] Investigator creates a scoped YouTube job or uses labelled fixtures.
- [ ] Content extraction shows nulls/missing fields rather than fabricated values.
- [ ] AI classification is visibly advisory and includes limitations.
- [ ] Reviewer records a decision, rationale and attestation.
- [ ] Evidence snapshot/hash/manifest integrity verifies.
- [ ] PDF report is generated, watermarked and verified.
- [ ] No real survivor or private personal data is present.
- [ ] Team can explain what the platform cannot establish.

## 11. Test artefacts and reporting

Store test outputs as CI artefacts:
- unit/integration/E2E summaries;
- OpenAPI diff;
- schema introspection report;
- security scan results;
- AI evaluation metrics and error analysis;
- accessibility report;
- performance conditions/results;
- demo acceptance checklist;
- backup restore record.

A failed or skipped test must be visible. Do not mark a task complete by deleting, weakening or skipping its required test.


---

### 5.8 Live Screen Recording & Automated Extraction Tests

- Recording session creation requires `authorization_confirmed=true` and `evidence.read` permission.
- Permission denial, browser unsupported fallback, pause/resume, stop, and unexpected stream `ended` events update UI and session state cleanly.
- Chunk upload maintains `sequence_no`, prevents duplicates via `Idempotency-Key` / `(session_id, sequence_no)`, and supports retry.
- Finalization computes server-side SHA-256 over assembled recording bytes and links an `evidence_records` entry.
- Frame extraction preserves `timestamp_ms`, `frame_seq`, and per-frame SHA-256 without overwriting the original recording.
- OCR pipeline preserves confidence scores, marks uncertain text, deduplicates overlapping lines, and allows human corrections in `reviewed_text` without altering `raw_ocr_text`.
- Chain-of-custody audit entries are recorded for start, pause, resume, stop, chunk upload, finalization, extraction, OCR, review, and AI analysis.
