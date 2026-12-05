# Document 2 — Software Requirements Specification (SRS)

> Related: [README](README.md) · [01 PRD](01-product-requirements-document.md) · [03 Functional requirements](03-functional-requirements.md) · [04 NFRs](04-non-functional-requirements.md) · [05 Architecture](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [16 Testing](16-testing-and-deployment-plan.md)
>
> Structure follows IEEE 830 / ISO/IEC/IEEE 29148. Detailed requirements are in docs 03 and 04. This document defines context, interfaces and constraints.

## 1. Introduction

### 1.1 Purpose
This SRS specifies the software requirements for **SafeVoice** (working name, D-01), a web platform that:
- educates the public about technology-facilitated gender-based violence (TFGBV) with an Ethiopia-first focus;
- accepts anonymous incident reports;
- lets authorised investigators collect specific public social-media content, classify it with AI, preserve it as integrity-protected evidence, review it, and export evidence reports.

Intended readers: developers (and the Google Antigravity agents driving implementation), QA, the operating partner's legal and technical reviewers, and hackathon judges.

### 1.2 Scope
**In scope:** the public web environment (Modules A–G); the restricted investigation environment (Modules H–N, P, U); background workers; integration with the YouTube Data API v3, the X API v2 (optional), one LLM provider (optional) and S3-compatible storage.

**Out of scope:** native mobile apps; platform-wide monitoring; deanonymisation; legal case management; payments; any public display of accounts or reports.

### 1.3 Definitions, acronyms, abbreviations
Canonical terms (roles, statuses, categories, identifiers, module codes) are defined in [README §3](README.md#3-canonical-vocabulary). Additional terms:

| Term | Definition |
|------|------------|
| TFGBV | Technology-facilitated gender-based violence (UN Women definition, doc 01 §1) |
| OSINT | Open-source intelligence: information collected from publicly available sources |
| Content item | One logical piece of platform content (comment, post, video) — `content_items` |
| Snapshot | An immutable capture of a content item at a point in time — `content_snapshots` |
| Evidence record | A content item that has been selected for human review and possible reporting — `evidence_records` |
| Manifest | The canonical JSON listing all hashes for an evidence record (doc 10 §4) |
| Scoped scan | Collection of the comments under **one** YouTube video, bounded by `max_comments` |
| Manual capture | Human-entered content (transcription plus screenshot) for platforms without API access |
| Demo mode | Synthetic fixtures with `source_mode=DEMO`, always visibly labelled |
| RAG | Retrieval-augmented generation |
| MFA / TOTP | Multi-factor authentication / time-based one-time password (RFC 6238) |
| PDP Proclamation | Ethiopia Personal Data Protection Proclamation No. 1321/2024 |

### 1.4 References
See [README §5 reference register](README.md#5-reference-register-sources-used-across-the-documents). The most important are the YouTube API Services Developer Policies, the YouTube quota table, the X API pricing page, the PDP Proclamation overview and the CIR reports.

### 1.5 Overview
§2 describes the product context and constraints. §3 specifies external interfaces. §4 summarises system features and points to doc 03. §5 covers data. §6 covers verification.

## 2. Overall description

### 2.1 Product perspective
SafeVoice is a new, self-contained system. It is a **modular monolith**: a Next.js frontend, a FastAPI backend, a worker process sharing the backend codebase, PostgreSQL with pgvector, S3-compatible object storage and ClamAV. Doc 05 has the diagrams.

```mermaid
flowchart LR
    subgraph SafeVoice
        FE[Next.js web] --> BE[FastAPI API]
        BE --> DB[(PostgreSQL)]
        BE --> OS[(Object storage)]
        WK[Worker] --> DB
        WK --> OS
        WK --> AV[ClamAV]
    end
    WK --> YT[YouTube Data API v3]
    WK --> XA[X API v2 — optional]
    WK --> LLM[LLM provider — optional]
    BE --> LLM
```

### 2.2 Product functions (summary)
1. Serve public educational content, case studies, safety guides and a resource directory (A–E).
2. Answer safety questions through a RAG assistant with an emergency mode (F).
3. Accept anonymous incident reports with file uploads, and issue a reference + tracking code (G).
4. Collect specific public content through official APIs or manual capture (H, I).
5. Classify content into the 7 categories with context flags and explanations (J).
6. Present public account information associated with content (K).
7. Preserve evidence with SHA-256 hashing, snapshot chains and integrity verification (L).
8. Support a human review workflow with decisions, notes and information requests (M).
9. Generate PDF evidence reports (N).
10. Provide a dashboard and administration (P, U).

### 2.3 User classes and characteristics

| Class | Role key | Technical skill | Access | Frequency |
|-------|----------|-----------------|--------|-----------|
| Public visitor | `public` | Low; mobile; possibly low bandwidth | Public routes | Occasional |
| Reporter | `reporter` (capability) | Low; may be distressed | Report + track | Once or a few times |
| Investigator | `investigator` | Medium; trained on the code of conduct | Restricted app, MFA | Daily or weekly |
| Administrator | `admin` | Medium–high | Restricted app + admin, MFA | Weekly |

### 2.4 Operating environment
- **Clients:** current Chrome, Firefox, Safari and Edge (last 2 versions); Android Chrome on mid-range devices (2 GB RAM); iOS Safari 16+. JavaScript is required for the report form and assistant. Public content pages must render readable HTML without JavaScript (SSR).
- **Server:** Linux x86-64, Docker 24+, Docker Compose v2. Minimum 4 vCPU / 8 GB RAM (16 GB if `afro-xlmr-large-76L` is loaded).
- **Runtime:** Node.js 20 LTS (Next.js 15), Python 3.12, PostgreSQL 16 with pgvector, MinIO (dev) or S3/R2 (prod), ClamAV, Caddy 2.

### 2.5 Design and implementation constraints

| ID | Constraint | Source | Consequence |
|----|-----------|--------|-------------|
| C-01 | YouTube API data (non-authorised) may be stored **≤ 30 calendar days**, after which it must be deleted or refreshed. No storing of statistics beyond 30 days. No scraping. No caching of audiovisual content | [YouTube Developer Policies III.E.1, III.E.4, III.E.6](https://developers.google.com/youtube/terms/developer-policies) | `refresh_platform_data` job; purge on source loss; no video download; no headless screenshots (OS-07, doc 10 §6) |
| C-02 | YouTube default quota is 10,000 units/day. List methods cost 1 unit per page. `search.list` is limited to 100 calls/day | [Quota table](https://developers.google.com/youtube/v3/determine_quota_cost) | Quota budget setting (`youtube_daily_unit_budget`=8000), no reliance on `search.list` |
| C-03 | X API is pay-per-use: $0.005 per post read, $0.010 per user read, cap of 3M post reads/month | [X pricing](https://docs.x.com/x-api/getting-started/pricing) | X connector disabled by default; monthly USD budget (D-06) |
| C-04 | Ethiopia PDP Proclamation No. 1321/2024; regulator: Ethiopian Communications Authority | [MoFo overview](https://www.mofo.com/privacy-library/ethiopia) | Consent capture, data minimisation, deletion requests, controller registration via the partner (D-02), cross-border transfer decision (D-03). Detailed obligations: *verify against the full text* (doc 12 §11) |
| C-05 | Sending restricted personal data to a foreign LLM API is a cross-border transfer | C-04 | `llm_enabled_restricted=false` by default (D-05); the encoder-only path must be fully functional |
| C-06 | Amharic (Ethiopic script) must render in the UI and PDFs | — | Noto Sans Ethiopic shipped with the frontend and embedded in WeasyPrint reports |
| C-07 | Meta Content Library and TikTok Research API access require qualifying research institutions; Ethiopia is not an eligible TikTok region | [Meta](https://developers.facebook.com/docs/content-library-and-api/get-access), [TikTok](https://developers.tiktok.com/products/research-api) | No connectors for Facebook, Instagram or TikTok in scope; manual capture only |
| C-08 | Reddit Data API requires pre-approval for all new clients (reported; *verify*) | [Third-party summary](https://data365.co/blog/reddit-api-pricing) | No Reddit connector in the MVP |
| C-09 | Hackathon time box | Brief | Strict MoSCoW (doc 14); a single-host deployment |
| C-10 | Stack is fixed per README §3.9 | Team decision | Deviations need a decision-log entry |

### 2.6 Assumptions and dependencies

| ID | Assumption / dependency | If false |
|----|------------------------|----------|
| AS-01 | A Google Cloud project with the YouTube Data API v3 enabled and an API key is available | Demo mode only (clearly labelled) |
| AS-02 | The default 10,000-unit quota is sufficient (a scan of 2,000 comments ≈ 20–25 units) | Lower `scan_max_comments` |
| AS-03 | An LLM provider key is available (default Gemini API) | Encoder-only classification; the assistant returns retrieved passages without generation |
| AS-04 | The public YouTube comment fields `authorDisplayName`, `authorChannelId`, `authorChannelUrl`, `publishedAt`, `textOriginal` remain available | Store nulls; adapt the connector |
| AS-05 | A partner organisation will act as data controller before real data is used (D-02) | Production use is blocked; only the demo and the team's own test content are allowed |
| AS-06 | At least one team member can review Amharic content and model outputs | Amharic stays "experimental"; no Amharic topic pages |
| AS-07 | The Hugging Face models `cardiffnlp/twitter-roberta-base-hate-latest` (CC-BY-4.0) and `Davlan/afro-xlmr-large-76L` (MIT) stay downloadable | Pin revisions; mirror weights into the image at build time |

## 3. External interface requirements

### 3.1 User interfaces
- Two visual identities: public (warm, supportive) and restricted (neutral, dense, professional). Doc 11 specifies them.
- Every page defined in README §3.8a (P-01…P-13, P-R01…P-R16) must implement loading, empty, error and success states.
- A persistent **Quick exit** control on all public pages (doc 11).
- AI output always carries the label "AI detection — requires human review. Not a finding of wrongdoing."
- Demo data always carries a red "DEMONSTRATION DATA — not real" banner.

### 3.2 Hardware interfaces
None beyond standard client devices and servers. No camera or GPS access is requested.

### 3.3 Software interfaces

| ID | System | Interface | Operations used | Data received | Notes |
|----|--------|-----------|-----------------|---------------|-------|
| SI-01 | YouTube Data API v3 | HTTPS REST, API key | `comments.list` (by `id`; replies by `parentId`), `commentThreads.list` (by `videoId`, `maxResults=100`, paginated), `videos.list` (`snippet`), `channels.list` (`snippet`) | Comment ID, `textOriginal`, `textDisplay`, `authorDisplayName`, `authorChannelId`, `authorChannelUrl`, `publishedAt`, `updatedAt`, `parentId`, `videoId`; video title, channel and publish time; channel title, custom URL and `publishedAt` | 1 unit per call or page. No `search.list` in the MVP. Policies C-01. OS-02, OS-03 |
| SI-02 | X API v2 (optional) | HTTPS REST, OAuth 2.0 app-only bearer token | Post lookup by ID; user lookup by ID | Post ID, text, `created_at`, `author_id`; username, name, `created_at` | Billed per resource (C-03). Disabled by default. OS-05. Exact field names are confirmed at implementation against the X docs |
| SI-03 | LLM provider (optional) | HTTPS, provider SDK behind a `LLMProvider` interface | Text generation with structured (JSON-schema) output; streaming; optionally embeddings | Classification JSON; assistant answers | Default Gemini API; switchable. Restricted data gated by D-05. AI-04, AI-10 |
| SI-04 | S3-compatible storage | S3 API (boto3) | PutObject, GetObject, DeleteObject, CopyObject, presigned GET | — | Buckets: `quarantine`, `evidence`, `raw`, `reports`, `public-media`. SSE required |
| SI-05 | ClamAV `clamd` | TCP 3310, INSTREAM | Stream scan | CLEAN / FOUND / ERROR | SEC-02 |
| SI-06 | PostgreSQL 16 | libpq via SQLAlchemy 2 / psycopg 3 | — | — | Extensions: pgvector, pgcrypto, citext |
| SI-07 | Hugging Face Hub | HTTPS (build time only) | Model download at a pinned revision | Weights | No runtime dependency |
| SI-08 | Internet Archive SPN2 (SHOULD) | HTTPS | Save Page Now capture | Archive URL / job ID | Admin-only (EV-06) |
| SI-09 | SMTP relay (optional, D-09) | SMTP + STARTTLS | Send a notification digest | — | Never contains incident content |
| SI-10 | Captcha provider (decision in doc 12 §9) | HTTPS token verification | Verify the token on `POST /incidents` | pass/fail | SEC-03 |

### 3.4 Communication interfaces
- All external traffic is HTTPS (TLS 1.2+; TLS 1.3 preferred) terminated at Caddy, with HSTS.
- Browser ↔ server: same-origin only (`/api/*` proxied by Next.js to FastAPI). Session cookie `sv_session` is HttpOnly, Secure and SameSite=Strict.
- Server ↔ server: an internal Docker network. The worker's egress is limited to an allow-list (`*.googleapis.com`, `api.x.com`, the LLM endpoint, the captcha provider, `web.archive.org`).
- The assistant streams via Server-Sent Events.

## 4. System features

The complete feature specification, with IDs, priorities and acceptance criteria, is in **[doc 03](03-functional-requirements.md)**. Feature groups map one-to-one to modules A–U (README §3.1):

| Feature group | Doc 03 section | API (doc 07) | Pages |
|---------------|----------------|--------------|-------|
| Public awareness (A–E) | §A–§E | §12 | P-01…P-08, P-12, P-13 |
| AI assistant (F) | §F | §14 | P-07 |
| Incident reporting (G) | §G | §3 | P-09, P-10, P-11 |
| Collection & extraction (H, I) | §H, §I | §5, §6 | P-R08 |
| AI detection (J) | §J | §7 | P-R07 |
| Account identification (K) | §K | §6.4–6.6 | P-R07, P-R16 |
| Evidence & verification (L, M) | §L, §M | §8, §9 | P-R06, P-R07 |
| Reports (N) | §N | §10 | P-R09 |
| Dashboard (P) | §P | §11 | P-R03 |
| Administration (U) | §U | §1, §2, §13, §15 | P-R01, P-R02, P-R10…P-R15 |
| End-to-end MVP workflow | §E2E | — | — |

Non-functional requirements are in **[doc 04](04-non-functional-requirements.md)**.

## 5. Data requirements
- The logical and physical data model, constraints, the ERD, the sensitive-data classification and the retention schedule are in **[doc 06](06-database-schema-and-erd.md)**.
- Data integrity rules (hashing, immutability triggers, chains) are in doc 06 §4.10, §6.1 and doc 10.
- Data retention and deletion are in doc 06 §8 and doc 12 §7.
- Inputs are validated at the API layer (Pydantic, `extra="forbid"`) **and** by database constraints.

## 6. Other requirements
- **Legal and ethical:** doc 12 §2–§3 (non-goals as guarantees) and §11 (Ethiopian law).
- **Internationalisation:** English and Amharic UI strings (D-07). Content tables carry `locale`.
- **Licences:** third-party models and datasets are used per their licences. Licences not stated in the source (UHH Amharic dataset, AfriHate, EDOS) must be confirmed before redistributing derived models (doc 08).

## 7. Verification
Each requirement in docs 03 and 04 names its verification method (test, inspection, demonstration or analysis) and its test task. The test strategy, environments, CI gates and the demo acceptance checklist are in **[doc 16](16-testing-and-deployment-plan.md)**. The end-to-end MVP acceptance test is FR-E2E-01, automated in TST-03.
