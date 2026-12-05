# Document 5 — System Architecture

> Related: [01 PRD](01-product-requirements-document.md) · [02 SRS](02-software-requirements-specification.md) · [03 Functional requirements](03-functional-requirements.md) · [04 NFRs](04-non-functional-requirements.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [09 OSINT](09-osint-collection-strategy.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [12 Security](12-security-and-privacy-specification.md) · [13 Tasks](13-development-task-breakdown.md) · [16 Testing & deployment](16-testing-and-deployment-plan.md)

**Status:** implementation baseline. This document defines the architecture boundary; it does not authorize real-survivor-data processing. Decisions marked `D-xx` remain subject to the project decision register/README and the gates in doc 12.

## 1. Architecture decision summary

SafeVoice is a self-contained, web-based platform that combines a public awareness service with a restricted, staff-only evidence review workspace. It is a **modular monolith**, not a collection of independently deployed microservices.

| Concern | Selected baseline | Rationale / constraint |
|---|---|---|
| Public and restricted web UI | Next.js (React) + TypeScript + Tailwind CSS | One frontend, distinct public and authenticated route groups |
| Backend | Python + FastAPI + Pydantic | Typed API contracts, Python ecosystem for collection and ML |
| Primary database | PostgreSQL | Transactional records, constraints, append-only evidence/audit data |
| Vector search | pgvector extension | RAG embeddings live beside their source content; no separate vector service for MVP |
| Background work | Separate worker process using the backend codebase | Long-running collection, refresh, scanning, classification and report jobs do not block HTTP requests |
| File/object storage | S3-compatible private object storage | Evidence files, exports and quarantined uploads; MinIO for local/demo |
| Malware scanning | ClamAV service | Uploads are quarantined until scanning and validation succeed |
| Reverse proxy/TLS | Caddy | HTTPS termination and routing in a single-host deployment |
| AI | Hugging Face encoder baseline + optional contextual LLM + RAG | AI is advisory, versioned and never a finding of wrongdoing |
| Collection | Official platform APIs and manual human capture | No scraping behind authentication, access-control bypass, stealth automation or prohibited collection |
| Authorization | Server-side sessions + MFA + RBAC | Invite-only restricted workspace; permissions enforced by API |
| Observability | Structured redacted logs, metrics and health checks | No sensitive content or PII in logs |

The stack is intentionally modest for a 72-hour hackathon and a single-host demonstration. Production hardening, partner governance, legal review and operational staffing are separate go-live gates.

## 2. System context

### 2.1 Actors

- **Public visitor:** reads educational content, case studies, safety guides and support resources.
- **Reporter:** voluntarily submits an incident report, optionally anonymously, uploads supporting material and uses a secret tracking code.
- **Investigator/reviewer:** accesses assigned incidents, scoped collection results, classifications and evidence; records human decisions.
- **Administrator:** manages users, roles, public content, settings, retention jobs and audit review.
- **External platform API:** returns only fields available under its documented API and the project's approved access.
- **AI provider/model runtime:** receives only the data explicitly permitted by doc 08 and doc 12.
- **Object store / malware scanner:** stores and scans uploaded files without making them public.

### 2.2 Context diagram

```mermaid
flowchart LR
  Visitor[Public visitor] --> Web[Next.js web app]
  Reporter[Reporter] --> Web
  Staff[Investigator / admin] --> Web
  Web -->|HTTPS JSON| API[FastAPI modular backend]
  API --> DB[(PostgreSQL + pgvector)]
  API --> Store[(Private S3-compatible storage)]
  API --> Queue[(PostgreSQL job queue / job tables)]
  Worker[Worker process] --> Queue
  Worker --> DB
  Worker --> Store
  Worker --> AV[ClamAV]
  Worker --> Platforms[Approved platform APIs]
  Worker --> AI[Encoder / optional LLM]
  API --> Audit[Append-only audit chain]
  Audit --> DB
```

## 3. Deployment topology

### 3.1 Logical services

1. **`caddy`** — public ingress, TLS, security headers and reverse proxy.
2. **`frontend`** — Next.js server-rendered/public application and restricted dashboard.
3. **`api`** — FastAPI HTTP application; owns validation, authorization, business rules and transactions.
4. **`worker`** — same backend package, separate process; claims and executes durable jobs.
5. **`db`** — PostgreSQL with pgvector; not exposed publicly.
6. **`object-storage`** — S3-compatible service; private buckets only.
7. **`clamav`** — malware scanning daemon; reachable only by backend/worker.
8. **Optional model runtime** — local encoder process or approved external LLM provider, gated by feature flags and data mode.

### 3.2 Deployment diagram

```mermaid
flowchart TB
  Internet --> Caddy
  subgraph PrivateNetwork[Private application network]
    Caddy --> Next[Next.js]
    Caddy --> FastAPI[FastAPI]
    Next --> FastAPI
    FastAPI --> PG[(PostgreSQL / pgvector)]
    FastAPI --> S3[(Private object store)]
    FastAPI --> AV[ClamAV]
    FastAPI --> Worker[Worker]
    Worker --> PG
    Worker --> S3
    Worker --> AV
    Worker --> YT[YouTube Data API]
    Worker --> XAPI[X API v2 - disabled by default]
    Worker --> Models[Approved model runtime]
  end
```

Only Caddy is exposed to the public network. PostgreSQL, object storage administration, ClamAV and worker control interfaces must not be publicly reachable. External API credentials are stored as secrets, never in source control or frontend variables.

### 3.3 Local development

Use Docker Compose for reproducible local dependencies. Developers may run Next.js and FastAPI directly, but PostgreSQL/pgvector, object storage and ClamAV should match the Compose configuration. The canonical service names, ports, environment variables and commands must be recorded in the root `README.md`/`.env.example` and doc 15. Do not silently change ports or variable names in implementation.

## 4. Backend module boundaries

The backend is a modular monolith. Modules share one database and deploy as one API plus one worker, but each module owns its business rules.

| Module | Owns | Must not own |
|---|---|---|
| `auth` | login, MFA, sessions, invitations, password lifecycle | incident business data |
| `authorization` | permission checks and role resolution | UI-only access decisions |
| `public_content` | topics, guides, stories, resources, homepage settings | restricted case files |
| `reporting` | public report submission, tracking, replies/deletion requests | public account discovery |
| `collection` | connector registry, scoped jobs, API quotas, refresh/purge | broad keyword monitoring |
| `extraction` | normalized content and account records from permitted source responses | unsupported/private attributes |
| `classification` | encoder/LLM orchestration, fusion, limitations and versions | human review decisions |
| `evidence` | immutable snapshots, files, hashes, manifests and integrity checks | editing original evidence |
| `review` | queue, claims, review decisions, notes and assertions | automated guilt decisions |
| `reports` | evidence report generation and verification | public offender lists |
| `assistant` | RAG over approved public corpus and safety routing | incident/evidence access |
| `audit` | append-only security and evidence audit events | mutable operational notes |
| `administration` | users, roles, settings, retention and jobs | bypassing module authorization |

Modules communicate through typed service functions and database transactions. Avoid circular imports. External API calls, malware scans, model inference, PDF generation and large file processing belong in workers.

## 5. Data flow architecture

### 5.1 Public report intake

```mermaid
sequenceDiagram
  actor Reporter
  participant UI as Next.js report form
  participant API as FastAPI
  participant DB as PostgreSQL
  participant Store as Private object storage
  participant AV as ClamAV
  Reporter->>UI: Submit report + consent + optional files
  UI->>API: POST /reports
  API->>API: Validate, rate-limit, verify anti-bot token
  API->>DB: Create incident + encrypted contact + tracking secret hash
  API-->>UI: Reference + one-time tracking code
  UI->>API: Upload file using restricted upload flow
  API->>Store: Quarantine object
  API->>AV: Scan object
  AV-->>API: Clean / infected / error
  API->>DB: Record scan state and audit event
  API-->>UI: Upload state
```

The tracking secret is displayed once. Only its hash is stored. Tracking endpoints return coarse status and safe, generic messages; they never reveal whether an arbitrary incident reference exists.

### 5.2 Investigation workflow

```mermaid
flowchart TD
  A[Authorized staff creates scoped collection job] --> B[Validate platform, URL and scope]
  B --> C[Connector calls approved API]
  C --> D[Store raw response under restricted retention]
  D --> E[Normalize supported fields]
  E --> F[Create content item and immutable snapshot]
  F --> G[Hash snapshot and evidence manifest]
  G --> H[Run classification if enabled]
  H --> I[Human review queue]
  I --> J{Reviewer decision}
  J -->|Relevant evidence| K[Record rationale and attestation]
  J -->|Not relevant / insufficient| L[Record rationale and status]
  K --> M[Evidence report]
  L --> M
  M --> N[Integrity verification]
```

AI output is a triage signal. A reviewer must independently inspect the source and record a rationale. The system must preserve the distinction between source content, derived classification and human assertion.

### 5.3 Public AI assistant

The assistant retrieves only `PUBLISHED` rows from the approved content corpus. It does not query incident reports, investigator notes, evidence snapshots or account records. It redacts likely PII before any permitted model call, does not store conversation content and returns citations to public pages. Emergency detection routes to a fixed, reviewed response without an LLM call.

## 6. Trust boundaries and security zones

| Zone | Components | Trust level | Controls |
|---|---|---|---|
| Public edge | Caddy, public Next.js pages | Untrusted input | TLS, headers, rate limits, strict validation |
| Authenticated UI | Restricted Next.js pages | User session is not sufficient by itself | MFA, CSRF protection, no sensitive local storage |
| Application | FastAPI modules | Trusted only after validation/authz | RBAC per endpoint, schema validation, audit |
| Data | PostgreSQL, object store | Highly restricted | Network isolation, encryption, least-privilege service accounts |
| Worker | Background jobs | Privileged service identity | Job-type allowlist, bounded retries, scoped credentials |
| External providers | Platform APIs, model providers | Outside control | Data minimisation, explicit provider gates, timeouts, quotas |

All external input—including API responses, uploaded files, user-provided URLs and model output—is untrusted.

## 7. Cross-cutting architecture rules

- Public and restricted routes share a frontend deployment but not authorization assumptions. The API is the security boundary.
- No restricted data is returned by a public API, search index, sitemap, CDN cache or assistant retrieval.
- Every restricted endpoint declares one permission key from doc 06 §3.5 and doc 07.
- Sensitive reads and writes create audit events. Audit events do not contain raw report text, contact values, file contents or secrets.
- Evidence originals are immutable after acceptance. Corrections create a new version/snapshot and an auditable relationship; they do not overwrite the original.
- Store hashes and manifests separately from mutable display metadata.
- All job handlers are idempotent or use an idempotency key and durable state transition.
- Jobs have bounded attempts, explicit terminal failure states and operator-visible error codes.
- Use UTC in storage; localize display in the UI.
- Feature flags for X, restricted LLM, external archive and other optional capabilities live in `system_settings`, not in frontend code.
- Demo data is labelled `DEMO`, visually watermarked where applicable and segregated from any future real-data environment.
- No hidden browser automation, credential collection, CAPTCHA bypass, login scraping, private-group scraping or access-control circumvention.

## 8. Availability, failure and recovery

| Dependency failure | Required behaviour |
|---|---|
| YouTube API quota exhausted | Mark job `QUOTA_EXCEEDED`; do not retry aggressively; show operator-safe guidance |
| Platform returns 403/404/comments disabled | Record source-unavailable reason; do not infer content or fabricate fields |
| Object store unavailable | Do not mark evidence accepted; preserve job state and retry safely |
| ClamAV unavailable | Keep upload quarantined; never release it as clean |
| Encoder unavailable | Mark classification unavailable; preserve source and allow human review |
| LLM disabled/unavailable | Use encoder-only result where supported, otherwise label classification unavailable; never invent an explanation |
| PostgreSQL unavailable | Fail closed; no in-memory substitute for evidence or audit writes |
| PDF generation fails | Keep evidence state unchanged; allow retry and record failure |

## 9. Architecture quality attributes

- **Security:** least privilege, encryption, auditability and private storage are release gates.
- **Integrity:** append-only evidence and audit data, deterministic canonicalization and verification.
- **Maintainability:** modular boundaries, typed contracts, migrations and automated contract tests.
- **Portability:** Docker Compose and S3-compatible storage; avoid provider-specific assumptions in domain logic.
- **Low bandwidth:** server-rendered public content, compressed assets, paginated restricted tables and resumable/size-limited uploads.
- **Accessibility:** follow doc 11; automated accessibility checks are necessary but not sufficient.
- **Observability:** metrics and structured logs use IDs/statuses only; redact sensitive values.

## 10. Architecture decisions requiring explicit approval

| ID | Decision | Current baseline | Approval gate |
|---|---|---|---|
| D-02 | Operating/partner organisation and data controller | Not confirmed | Before real survivor reports are accepted |
| D-03 | Whether/how real data may be processed | Demo-only | Before production data |
| D-05 | Restricted-data LLM use | Disabled by default | Explicit security/privacy and partner approval |
| D-06 | X API budget | Disabled by default | Budget owner approval |
| D-08 | Investigator vetting and code of conduct | Required, process to be defined | Before staff access |
| D-09 | Email notifications | Off; no email by default | Privacy review |
| D-10 | Research API eligibility | Not assumed | Written platform eligibility |
| D-11 | Anti-bot mechanism | Proposed proof-of-work/captcha approach in doc 12 | Security review and accessibility review |

## 11. Architecture acceptance criteria

- [ ] Deployment diagram and service boundaries match Compose configuration.
- [ ] Only the reverse proxy is publicly exposed.
- [ ] API and worker use the same domain services but run as separate processes.
- [ ] PostgreSQL includes pgvector and migrations are reproducible.
- [ ] Object storage buckets are private; no public object ACLs.
- [ ] ClamAV failure keeps uploads quarantined.
- [ ] Restricted data is not available to public pages, public APIs or RAG.
- [ ] Worker jobs are durable, bounded and auditable.
- [ ] Demo/real data separation is enforced, not merely labelled in the UI.
- [ ] All architecture deviations are recorded as decisions and reflected in docs 06, 07, 09, 13, 15 and 16.


---

## 12. Continuous Screen Recording & Automated Extraction Extension

The modular monolith is extended with a `recording` domain module and `recordings` private S3 bucket:

- **Frontend Capture Engine (`frontend/components/restricted/LiveCaptureStudio.tsx`):** Uses browser `navigator.mediaDevices.getDisplayMedia()`, `MediaStream`, and `MediaRecorder` to capture user-selected screens, windows, or tabs. Streams periodic chunks to `POST /api/v1/recordings/{session_id}/chunks` with sequence numbers and idempotency keys.
- **Backend `recording` Module (`backend/app/recording/`):** Owns `recording_sessions`, `recording_chunks`, `recording_bookmarks`, `extracted_frames`, `ocr_transcripts`, and `transcript_entries`.
- **Worker Processing Pipeline:** On `POST /api/v1/recordings/{session_id}/finalize`, the API computes the assembled recording's SHA-256, stores it in the private `recordings` bucket, links an `evidence_records` entry (`PENDING_REVIEW`), and enqueues `process_recording` on the `jobs` queue. The worker extracts keyframes/scene-change frames, hashes each frame, runs OCR, constructs a deduplicated, timestamp-linked transcript, and records chain-of-custody audit events.
- **Permissions-Policy:** Caddy sets `Permissions-Policy: display-capture=(self), camera=(), microphone=(), geolocation=()` so screen capture works strictly on first-party origin after explicit user gesture.
