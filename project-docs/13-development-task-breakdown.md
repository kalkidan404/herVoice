# Document 13 — Development Task Breakdown

> Related: [05 Architecture](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [09 OSINT](09-osint-collection-strategy.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [11 UI/UX](11-ui-ux-page-and-component-specification.md) · [12 Security](12-security-and-privacy-specification.md) · [14 MVP](14-mvp-scope-and-prioritization.md) · [15 Antigravity](15-antigravity-implementation-instructions.md) · [16 Testing](16-testing-and-deployment-plan.md) · [17 Roadmap](17-project-roadmap.md)

## 0. How to use this breakdown

Tasks are implementation units with one accountable human owner, one bounded AI-agent task and explicit acceptance evidence. Antigravity may produce code, but a human owns review, tests, security decisions and merge approval.

**Priority:** MUST = required for safe MVP demo; SHOULD = only after all MUST acceptance criteria pass; FUTURE = not part of the hackathon MVP. The priority assignments must remain consistent with doc 14.

**Definition of done for every task:**
1. Output files exist and match the architecture/contracts.
2. Acceptance criteria below are demonstrated.
3. Unit/integration/E2E tests relevant to the task pass.
4. No secrets, personal data or real survivor material are introduced.
5. Logs and error messages are reviewed for sensitive-data leakage.
6. Documentation and generated API/client/schema artefacts are updated.
7. Human reviewer approves the diff; agent self-approval is not sufficient.

## 1. Work lanes and ownership

| Lane | Primary responsibility | Typical tasks |
|---|---|---|
| Backend/security | API, auth, DB, encryption, permissions | BE, DB, AU, SEC |
| Frontend | Public pages, restricted dashboard, accessibility | FE |
| AI/ML | taxonomy, model pipeline, evaluation, RAG assistant | AI |
| OSINT/evidence/DevOps | connectors, snapshots, storage, reports, deployment | OS, EV, DEP |
| Content/research/pitch (optional fifth person) | sourced public content, review, demo script | DB-07, content QA, demo |

For a four-person team, combine content/research with the OSINT/evidence lane only if the workload remains manageable. Do not combine security review with the sole implementer of the security-sensitive change.

## 2. Task catalogue

### 2.1 Foundation and infrastructure

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| DEP-01 | Docker Compose foundation | MUST | `infra/docker-compose.yml`, health checks, network/volume definitions | Services start; only Caddy is public; persistent volumes work | Compose smoke, port exposure test |
| DEP-02 | Environment and secrets template | MUST | `.env.example`, settings validation | Required secrets fail fast; no secret committed | secret scan, config tests |
| DEP-03 | Caddy reverse proxy/TLS config | MUST | Caddyfile | Security headers and route proxying work; internal services inaccessible externally | config validation, security-header test |
| DEP-04 | Deployment gate checklist | MUST | deployment checklist | No production mode without all gates in doc 16 | checklist review |
| DEP-05 | CI pipeline and branch protection | MUST | CI workflow, repository rules | lint, typecheck, tests, migrations and secret scan required | CI run |

### 2.2 Database tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| DB-01 | Alembic and PostgreSQL/pgvector setup | MUST | migration config, initial migration | Empty DB migrates successfully; pgvector extension available | migration up/down |
| DB-02 | Identity, RBAC and permission seeds | MUST | users/roles/permissions schema and seeds | Permission catalogue matches doc 06; investigator/admin roles seeded | authz matrix |
| DB-03 | Operational schema | MUST | incidents, jobs, content, accounts, evidence tables | Names, types, FKs, enums and constraints match doc 06 | schema introspection |
| DB-04 | Immutable records and audit chain | MUST | triggers, hash functions, append-only tables | Mutation attempts rejected; hash verification detects tampering | trigger and chain tests |
| DB-05 | Sensitive-field encryption integration | MUST | field crypto service and encrypted columns | AES-256-GCM with key version; plaintext absent from DB/logs | crypto roundtrip, key rotation |
| DB-06 | Indexes, retention and data-mode constraints | MUST | indexes, retention job support, mode constraints | Retention policy and DEMO/REAL isolation enforced | simulated-clock, mixed-mode tests |
| DB-07 | Public content seed data | MUST | sourced topic/guide/resource/case seeds | Only sourced, reviewed, publishable content appears publicly | content validation tests |

### 2.3 Authentication and security tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| AU-01 | Password login and lockout | MUST | login service | Argon2id; generic errors; lockout after configured failures | wrong password, lockout |
| AU-02 | Server-side sessions and CSRF | MUST | session store, cookie middleware | random session token stored hashed; rotation after MFA; CSRF on writes | session fixation, CSRF |
| AU-03 | TOTP MFA and recovery codes | MUST | MFA enrol/verify flow | MFA required for restricted workspace; replay rejected; recovery codes hashed | TOTP replay, recovery |
| AU-04 | RBAC enforcement | MUST | permission dependency | Every restricted API endpoint declares permission; fail closed | full endpoint authz matrix |
| AU-05 | Staff invitations and deactivation | MUST | invite/admin flows | No public staff signup; deactivation revokes sessions | invite, revoke tests |
| SEC-01 | Field encryption service | MUST | AES-GCM utility and key management interface | 🔒 fields encrypted/decrypted only in service layer | tamper, nonce, key-version |
| SEC-02 | Upload validation and malware scanning | MUST | quarantine flow, ClamAV integration | MIME/magic bytes/size validated; scan failure stays quarantined | malicious fixture, oversize |
| SEC-03 | Rate limiting and anti-abuse | MUST | rate-limit middleware | Report, tracking, login and assistant abuse limits enforced | threshold tests |
| SEC-04 | Tamper-evident audit log | MUST | audit event service and hash chain | Sensitive reads/writes logged; chain verifies | append-only, tamper |
| SEC-05 | Security headers and browser protections | MUST | CSP, HSTS, cookie flags | Required headers and secure cookie settings present | header tests |
| SEC-06 | Retention and deletion worker | MUST | `retention_sweep` | Purges expired payloads/files; creates audit record; handles legal hold explicitly | simulated clock |
| SEC-07 | Incident response runbook | SHOULD | security incident procedure | Roles, triage, containment, notification and evidence preservation documented | tabletop review |

### 2.4 Backend/API tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| BE-01 | FastAPI application factory | MUST | app factory, config, error envelope | Health endpoint; versioned router; request IDs | API smoke |
| BE-02 | Public content APIs | MUST | public route modules | Published-only filters and source metadata | public leakage tests |
| BE-03 | Incident report API | MUST | submit, tracking, deletion endpoints | Anonymous submission, one-time tracking secret, safe tracking response | report flow, brute force |
| BE-04 | File upload pipeline | MUST | upload endpoints, quarantine state | Validates, scans, stores privately and strips EXIF derivative | upload integration |
| BE-05 | Incident staff APIs | MUST | incident list/detail/status/assignment | Permission checks; contact reveal separated and audited | IDOR, authz |
| BE-06 | Collection job APIs | MUST | job create/list/cancel | Scope and URL allowlist; durable job state | invalid scope tests |
| BE-07 | Content/account APIs | MUST | content detail and account panel | Exact-match account lookup; allowlisted fields only | identity-field negative tests |
| BE-08 | Evidence/review APIs | MUST | evidence detail, claim, decision, notes | Human decision required; assertion types preserved | workflow integration |
| BE-09 | Integrity verification API | MUST | hash/manifest/chain verification | Correct result and explicit missing/purged source limitations | tamper tests |
| BE-10 | PDF report API | MUST | async generation/download/verify | Required sections, hashes, mode separation, demo watermark | PDF content/verify tests |
| BE-11 | CMS admin APIs | SHOULD | admin content CRUD | Publish validation and audit trail | role/publish tests |
| BE-12 | Admin settings and jobs APIs | MUST | settings, job operations | Feature flags server-side; admin permission only | authz/config tests |
| BE-13 | OpenAPI and TS client generation | MUST | OpenAPI artifact, generated client | API contract matches doc 07; CI detects drift | contract/typecheck |

### 2.5 OSINT and evidence tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| OS-01 | Connector interface and registry | MUST | typed connector protocol | Only approved connectors can register | registry allowlist |
| OS-02 | YouTube Data API v3 connector | MUST | video/channel/comment collection | Uses official API; max 2,000 comments; quota/error mapping | recorded response fixtures |
| OS-03 | Normalization and source provenance | MUST | normalizer, missing-field handling | Only returned fields; nulls + `missing_fields`; raw response restricted | schema fixture tests |
| OS-04 | Manual capture workflow | MUST | manual source form/upload linkage | URL/time/collector/provenance captured; manual/API distinction visible | workflow test |
| OS-05 | X API v2 connector | SHOULD | optional connector | Feature flag, entitlement and budget checks | fake provider tests |
| OS-06 | Collection quota and retry controls | MUST | quota ledger, bounded retry | No retry storms; quota errors mapped | retry/quota tests |
| OS-07 | 30-day refresh and purge | MUST | refresh worker | Refreshes permitted content; purges when required; unavailable state explicit | simulated provider |
| EV-01 | Canonical capture and SHA-256 | MUST | canonicalizer/hash service | Deterministic canonical JSON and SHA-256 | golden vectors |
| EV-02 | Immutable snapshots and manifest | MUST | snapshot chain and manifest | Append-only, previous hash and manifest verify | mutation/tamper tests |
| EV-03 | Evidence status lifecycle | MUST | status transitions/history | Allowed transitions only; every change attributed | state-machine tests |
| EV-04 | Human review and assertion types | MUST | reviewer UI/API | AI cannot set evidence decision; rationale/attestation required | role/state tests |
| EV-05 | Audit chain and custody timeline | MUST | custody events | Chronological attributed event list; chain integrity visible | chain tests |
| EV-06 | External archive integration | SHOULD | admin-only archive connector | Off by default; explicit approval; no public re-publication | fake provider |
| EV-07 | PDF evidence report | MUST | report template and PDF | Sections, caveats, font support, hashes, watermark | text extraction and visual QA |

### 2.6 AI/ML tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| AI-01 | Taxonomy and annotation set | MUST | `tax-v1`, contrast set | Categories and context flags documented; examples reviewed | taxonomy validation |
| AI-02 | Language identification | MUST | language module | English/Amharic handling; unknown state retained | language fixtures |
| AI-03 | Encoder baseline | MUST | model wrapper | Reproducible inference and version metadata | model smoke |
| AI-04 | Contextual LLM classifier | MUST with gate | provider adapter/prompt/schema | Called only when permitted; strict JSON; failure-safe | fake provider, schema |
| AI-05 | Amharic fine-tune | SHOULD | experiment artefacts | Only after dataset/license and native review gates | evaluation report |
| AI-06 | Score fusion | MUST | `fusion-v1` | Deterministic score, explicit missing-signal behaviour | golden fusion tests |
| AI-07 | Evaluation harness | MUST | gold set, metrics and bias report | Precision/recall/F1 and error analysis; no unsupported public claim | reproducibility |
| AI-08 | Explainability/limitations output | MUST | indicators/explanation | Fixed disclaimer; limitations always present | schema/label tests |
| AI-09 | Public-content RAG assistant | MUST | retrieval/generation pipeline | Published-only corpus, citations, no conversation storage | retrieval isolation |
| AI-10 | Safety filter/emergency mode | MUST | fixed emergency routing | Emergency response bypasses LLM | safety test suite |

### 2.7 Frontend tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| FE-01 | Design tokens and app shell | MUST | theme, typography, layouts | Public/restricted visual identities match doc 11 | visual smoke |
| FE-02 | Home page | MUST | P-01 | Sourced stats, featured cases and report CTA | Playwright |
| FE-03 | Education pages | MUST | P-02/P-03 | Ten topics, content warnings and sources | route/content tests |
| FE-04 | Case study pages | MUST | P-04/P-05 | Verified case/research-pattern distinction and sources | publish gating |
| FE-05 | Safety guides/resources | MUST | P-06/P-08 | Resource verification date and emergency resources | filter tests |
| FE-06 | AI assistant | MUST | P-07 | Citations, safety card, no conversation persistence | component/E2E |
| FE-07 | Report form/tracking | MUST | P-09/P-10/P-11 | Consent, upload state, one-time code, generic tracking | E2E |
| FE-08 | Login/MFA | MUST | P-R01/P-R02 | Secure challenge and error states | auth E2E |
| FE-09 | Investigator dashboard | MUST | P-R03/P-R04/P-R05 | Counts and filters; no public exposure | Playwright |
| FE-10 | Review queue/evidence detail | MUST | P-R06/P-R07 | Claim/release, decision, notes, integrity panel | workflow E2E |
| FE-11 | Collection UI | MUST | P-R08 | Exact URL, bounded scope and job state | validation tests |
| FE-12 | Reports UI | MUST | P-R09 | Generate/download/verify PDF | report E2E |
| FE-13 | Shared restricted components | MUST | panels, tables, forms, status badges | loading/empty/error/permission states implemented | component tests |
| FE-14 | Admin users/roles/settings | MUST | P-R10/P-R11/P-R12/P-R13/P-R15 | permission-gated controls and confirmation | authz E2E |
| FE-15 | Account panel | MUST | P-R16 | account ≠ person label; only allowed metadata | negative tests |
| FE-16 | CMS editor UI | SHOULD | P-R14 | draft/review/publish workflow | CMS E2E |
| FE-17 | Accessibility and responsive QA | MUST | audit fixes | Keyboard, screen-reader labels, contrast, mobile | axe + manual |

## 3. Dependency graph

```mermaid
flowchart TD
  DEP[DEP-01..05] --> DB[DB-01..06]
  DB --> AU[AU-01..05 / SEC-01..06]
  AU --> API[BE-01..13]
  DB --> OS[OS-01..07 / EV-01..07]
  API --> FE[FE-01..17]
  AI[AI-01..10] --> API
  AI --> FE
  OS --> EV[EV-01..07]
  EV --> REPORT[BE-10 / FE-12]
  ALL[All MUST tasks] --> TST[Doc 16 release gates]
```

## 4. Parallelization rules

- DB schema and UI wireframe work may proceed in parallel after contracts are agreed.
- Backend and frontend may proceed in parallel only against doc 07 request/response contracts.
- Connector and AI work may use recorded fixtures while the API foundation is built.
- Do not parallelize edits to the same migration, OpenAPI file, shared component or central settings module without assigning one integrator.
- A task branch must remain small and merge through review.
- Security-sensitive tasks require a reviewer other than the implementer.
- Never let two agents independently invent enum values, endpoint names, permission keys or schema fields.

## 5. Integration milestones

| Milestone | Required tasks | Exit evidence |
|---|---|---|
| M0 — runnable skeleton | DEP-01..05, DB-01, BE-01, FE-01 | Compose health, CI green |
| M1 — safe public site | DB-07, BE-02, FE-02..05, FE-17 | Published-only content and accessibility check |
| M2 — secure staff access | DB-02, AU-01..05, SEC-01, SEC-03..05, FE-08 | MFA + RBAC matrix green |
| M3 — report intake | BE-03..05, SEC-02, FE-07 | Anonymous report and safe tracking E2E |
| M4 — collection/evidence | OS-01..04, OS-06..07, EV-01..05, BE-06..09, FE-10..11 | Scoped YouTube/manual capture and integrity verification |
| M5 — AI and reports | AI-01..04, AI-06..10, EV-07, BE-10, FE-06/12/15 | Classification labelled advisory; report generated |
| M6 — demo-ready | all MUST tasks, doc 16 | End-to-end demo and go/no-go review |

## 6. Human review checklist for every task

- Does the diff match the named document contract?
- Are permissions enforced server-side?
- Is any sensitive content logged, cached, indexed or stored in browser storage?
- Does the code assume a platform API returns fields that are not in recorded fixtures?
- Are errors bounded and safe?
- Are jobs idempotent and retry-limited?
- Are database changes reversible?
- Are tests meaningful and not weakened to pass?
- Are AI labels and limitations visible?
- Does the task create a public accusation or reveal an account/person identity?
- Does the task accidentally mix demo and real data?
- Are docs and traceability updated?

## 7. Stop conditions

Stop and ask the human owner before proceeding if:
- an implementation requires an unapproved connector or collection method;
- a schema field conflicts with doc 06;
- an endpoint conflicts with doc 07;
- a feature needs real survivor data or a real operating partner;
- an LLM would receive restricted content while the gate is disabled;
- the agent cannot verify a provider response field;
- a migration would delete or rewrite evidence/audit records;
- a task would weaken security, privacy, retention or test requirements.


---

### 2.8 Continuous Screen Recording & Automated Extraction Tasks

| ID | Task | Priority | Outputs | Acceptance criteria | Tests |
|---|---|---|---|---|---|
| REC-01 | Recording session & chunk schema + APIs | MUST | `recording_sessions`, `recording_chunks`, `recording_bookmarks`, `extracted_frames`, `ocr_transcripts`, `transcript_entries`, `/recordings/*` endpoints | Session lifecycle, ordered chunk upload with idempotency, finalization SHA-256, audit events | session, chunk retry/dedup, authz tests |
| REC-02 | Frame extraction & OCR transcript worker | MUST | `app/recording/extractor.py`, `app/recording/ocr.py`, `process_recording` job | Keyframe + scene-change extraction, per-frame SHA-256, deduplicated transcript with confidence & uncertainty | extraction, OCR uncertainty, dedup tests |
| REC-03 | Live Capture Studio UI & Brand Identity | MUST | `LiveCaptureStudio.tsx`, `RecordingReviewPanel.tsx`, brand tokens (`#59171B`, `#FED7B8`, dark `#200508`/`#8C484E`), illustrated logo/favicon | `getDisplayMedia` + `MediaRecorder` capture, persistent indicator, bookmarks, chunk upload, transcript review, AI analysis link | component, compatibility & workflow tests |
