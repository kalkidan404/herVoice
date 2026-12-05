# Document 15 — Antigravity Implementation Instructions

> Related: [README](README.md) · [05 Architecture §3.1 layout](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [13 Task breakdown](13-development-task-breakdown.md) · [14 MVP scope](14-mvp-scope-and-prioritization.md) · [16 Testing & deployment](16-testing-and-deployment-plan.md)

This document tells the team how to drive **Google Antigravity**, or any agentic coding tool, to implement the specification safely. The approach is deliberately tool-agnostic:

- **Check current Antigravity documentation** for exact feature names: agent modes, how workspace rules are loaded, artifact and review features, and parallel-agent management.
- Where this document says "rules file", use whatever mechanism Antigravity currently supports for persistent workspace instructions. If unsure, put the text in `AGENTS.md` at the repo root **and** paste it at the start of each agent session.

Assumptions: a 72-hour build (48-hour variant in doc 14 §8), 4–5 humans, Antigravity as the main code producer, and **every agent output reviewed by a human before merge**.

---

## 1. Workspace setup (do this in Phase 0, before the clock starts)

1. Create a Git repository (GitHub) with the default branch `main` protected: PRs required, and the CI checks from doc 16 §4 required.
2. Create the layout from doc 05 §3.1 as empty directories with `.gitkeep`:
   ```
   /AGENTS.md
   /project-docs/            ← copy this whole folder here, unchanged
   /backend/app/{routers,services,models,schemas,connectors,ai,evidence,reports,jobs,rag,security}/
   /backend/alembic/  /backend/tests/
   /frontend/app/(public)/  /frontend/app/(restricted)/app/  /frontend/components/{public,restricted,ui}/
   /frontend/lib/  /frontend/messages/
   /infra/  (docker-compose.yml, Caddyfile, .env.example)
   /ai-eval/ (datasets are NOT committed; download scripts only)
   /.github/workflows/
   ```
3. Add `.gitignore`. It must include: `.env`, `*.pem`, `ai-eval/data/`, `node_modules`, `__pycache__`, `.venv`, `minio-data/`, `pgdata/`.
4. Add `infra/.env.example` (§7). Each developer creates `.env` locally. **Never commit real keys.**
5. Install gitleaks as a pre-commit hook (doc 16 §4).
6. Put the rules text from §2 into `AGENTS.md`, and into Antigravity's workspace-rules mechanism if it has one.
7. Give Antigravity read access to the whole repo, but tell it (via the rules) that `project-docs/` is **read-only**.

## 2. Rules file — paste verbatim into `AGENTS.md`

```markdown
# AGENTS.md — Binding rules for any AI coding agent in this repository

## 0. Read first
- Before any task, read `project-docs/README.md` in full. It is the canonical source for roles,
  permissions, status enums, identifiers, table names, page IDs and task IDs. If any document
  disagrees with README, README wins.
- Then read the documents referenced by your task in `project-docs/13-development-task-breakdown.md`.
- `project-docs/` is READ-ONLY. Never edit it. If you find a contradiction or gap, STOP and report it.

## 1. Scope discipline
- Implement exactly the task ID you were given (e.g. "BE-05"). Do not implement other tasks,
  "nice-to-have" features, or refactor unrelated code.
- If a task depends on another task that is not merged, STOP and report the missing dependency.
- SHOULD tasks (AI-05, OS-05, EV-06, FE-16, BE-11) are only started when a human explicitly asks.

## 2. Contracts are fixed
- Database: follow `06-database-schema-and-erd.md` exactly (table names, column names, types,
  enums, constraints). Schema changes happen ONLY through Alembic migrations in `backend/alembic/`.
  Never use `Base.metadata.create_all()` outside tests.
- API: follow `07-api-specification.md` exactly (paths, methods, field names, error envelope,
  status codes). Do not add, rename or remove fields. If you believe the contract is wrong, STOP and
  ask; do not "fix" it silently.
- Frontend must call the API only through the generated client in `frontend/lib/api-client.ts`
  (regenerated from OpenAPI). Do not hand-write request types.

## 3. Truthfulness
- Never invent platform API capabilities, endpoints, fields, quotas or prices. Use only what is
  documented in `09-osint-collection-strategy.md`. If you need a field that is not there, STOP.
- Never invent statistics, organisations, phone numbers, case studies, quotations or sources.
  Public content comes only from the seed files prepared by humans (DB-07).
- Unknown values are `null`. Never fill in guessed timestamps, usernames or IDs.

## 4. Lawful collection only
- Never scrape. No headless-browser fetching of platform pages, no HTML parsing of platform sites,
  no unofficial/undocumented endpoints, no third-party scraping services.
- Only the connectors defined in doc 09: YouTube Data API v3, X API v2 (only if enabled),
  Manual Capture, Demo.
- Never bypass authentication, rate limits, privacy settings or platform protections.

## 5. Security and privacy (never violate)
- No secrets in code, tests, fixtures, logs or commit messages. Read them from environment
  variables via `backend/app/config.py`. Use `.env.example` for placeholders only.
- Every restricted endpoint must use the `require_permission(...)` dependency with the permission
  key from doc 07. No endpoint may be added without an explicit permission decision.
- Restricted data (incidents, content items, accounts, classifications, evidence, notes, reports,
  audit logs) must never be returned by any `/public/*` route or rendered in any `(public)` page.
- Fields marked 🔒 in doc 06 must go through the field-encryption service (SEC-01).
- Never log request bodies, content text, contact details, tracking codes, passwords, tokens or
  file names. Log IDs only.
- Every sensitive action listed in doc 12 §8 must call `audit_service.record(...)`.
- Files: validate by magic bytes, store under random keys, never trust client MIME or filename.

## 6. AI output labelling
- Every UI element, API response and PDF section that shows an AI classification must include the
  fixed label: "AI detection — requires human review. Not a finding of wrongdoing."
- Never remove, shorten or hide this label. Never present AI output as a verdict.
- Never auto-set an evidence record to RELEVANT_EVIDENCE or REJECTED; only a human review can.

## 7. Demo data
- Demo fixtures are synthetic and team-written. Every demo row has `is_demo=true` and
  `source_mode='DEMO'`. Fake IDs use the patterns `UC_DEMO_...` and `@demo_account_..`.
- Never use mock data in non-test production code paths. The only allowed source of demo data is
  `DemoConnector` and `DB-07` seed scripts.
- Any view showing DEMO data must render the red DemoBanner component.

## 8. Tests are part of the task
- Every task ships with the tests listed in its "Testing requirements" in doc 13.
- Run before declaring done:
  backend:  `alembic upgrade head && pytest -q`
  frontend: `npm run lint && npm run typecheck && npm test`
  e2e (when relevant): `npx playwright test`
- A task is not done until its acceptance criteria in doc 13 are demonstrably met. List each
  criterion and how you verified it in your final summary.

## 9. When to stop and ask
Stop and report (do not guess) when: a contract seems wrong or incomplete; a dependency is missing;
an external API behaves differently from doc 09; a test cannot pass without weakening a security
rule; you would need a new dependency not listed in the task; you would need to touch files owned
by another lane (see doc 15 §4).
```

## 3. Sequencing: phases, lanes and ready-to-paste prompts

### 3.1 Lanes (one human owner + one Antigravity agent session each)

| Lane | Owner | Directories the agent may write | Task prefixes |
|------|-------|---------------------------------|---------------|
| L1 Platform/Backend core | Backend lead | `backend/app/{main,config,db}.py`, `security/`, `models/`, `schemas/`, `routers/`, `services/`, `jobs/`, `alembic/` | DB, AU, BE, SEC |
| L2 Frontend | Frontend lead | `frontend/**` | FE |
| L3 AI/ML | AI lead | `backend/app/ai/`, `backend/app/rag/`, `ai-eval/` | AI |
| L4 OSINT + Evidence + DevOps | OSINT lead | `backend/app/connectors/`, `backend/app/evidence/`, `backend/app/reports/`, `infra/`, `.github/` | OS, EV, DEP |
| L5 Content + QA (optional 5th person) | Content lead | `backend/seed/content/*.json` (content only), `frontend/e2e/` | DB-07 content, TST-03/05 |

Cross-lane rule: shared files (`models/`, `schemas/`, `routers/__init__.py`) belong to L1. Other lanes request changes from L1. Services for evidence and collection (`services/evidence_service.py`, `services/collection_service.py`) are written by L4 **inside** `services/`, by agreement, with L1 reviewing.

### 3.2 Phase plan

```mermaid
flowchart TB
    P1["Phase 1 — Foundations (T+0 → T+8h)<br/>DB-01..06, BE-01, BE-02, AU-01..05, SEC-01, FE-01, DEP-01, AI-01, OS-01"]
    P2["Phase 2 — Contract freeze (T+8h)<br/>BE-13: OpenAPI generated, TS client committed"]
    P3["Phase 3 — Parallel build (T+8h → T+40h)<br/>L1: BE-03..10,12 · L2: FE-02..15 · L3: AI-02..04,06..10 · L4: OS-02..04,06,07, EV-01..05,07,08, SEC-02..04"]
    P4["Phase 4 — Integration (T+40h → T+56h)<br/>DB-07 seed, TST-02, TST-03, TST-04, SEC-05, SEC-06, FE-17"]
    P5["Phase 5 — Hardening & demo (T+56h → T+72h)<br/>TST-05, TST-06, DEP-02..04, SHOULD tasks if green"]
    P1 --> P2 --> P3 --> P4 --> P5
```

The 48-hour variant compresses Phase 3 to T+6h → T+28h and Phase 4 to T+28h → T+38h. Doc 17 §3 has the block plan.

### 3.3 Prompt template (use for every task)

```text
ROLE: You are implementing task {TASK_ID} for the SafeVoice repository.
READ FIRST: AGENTS.md, project-docs/README.md, project-docs/13-development-task-breakdown.md
           section {TASK_ID}, and these sections: {DOC REFS}.
INPUTS: {existing files/modules this task builds on}
OUTPUTS: {files expected, from doc 13}
CONSTRAINTS: Do not modify files outside {LANE DIRECTORIES}. Do not change the DB schema or
             API contract. No new dependencies except: {ALLOWED DEPS}.
ACCEPTANCE CRITERIA: copy from doc 13 {TASK_ID}.
TESTS: write and run {TESTS FROM DOC 13}; run the verification commands in AGENTS.md §8.
DELIVER: a short summary listing each acceptance criterion and how it was verified,
         the test output, and any open questions.
STOP AND REPORT IF: {task-specific stop conditions} or any AGENTS.md §9 condition occurs.
```

### 3.4 Ready-to-paste prompts by phase

**Phase 1 — L1 database foundation (DB-01…DB-06)**
```text
Implement DB-01 through DB-06 in order, one Alembic migration per task.
Read: README §3.4–3.7, doc 06 (all), doc 13 DB-01..DB-06.
Outputs: backend/app/models/*.py (SQLAlchemy 2.0 typed ORM), backend/alembic/versions/*,
triggers for: updated_at maintenance, content_snapshots immutability (doc 06 §4.10),
evidence_status_history + audit_logs append-only, CHECK constraints exactly as in doc 06.
Enable extensions pgvector, pgcrypto, citext. kb_chunks.embedding dimension from settings
EMBEDDING_DIM (default 384).
Acceptance: `alembic upgrade head` and `alembic downgrade base` both succeed on a clean
PostgreSQL 16; tests prove UPDATE/DELETE on content_snapshots (except allowed purge columns),
evidence_status_history and audit_logs raise errors; every table/column in doc 06 exists
(write a test that introspects the schema against a list derived from doc 06).
Stop if: any doc 06 constraint is ambiguous or pgvector is unavailable.
```

**Phase 1 — L1 auth (AU-01…AU-05, SEC-01)**
```text
Implement SEC-01 then AU-01..AU-05. Read: doc 07 §1–2, doc 12 §5–6, doc 06 §3.
Server-side sessions in user_sessions (token hash only), cookies sv_session + sv_csrf exactly as
doc 07 §0, Argon2id via argon2-cffi, TOTP via pyotp (±1 step, no reuse), recovery codes hashed,
lockout after 5 failures for 15 min, rate limits 5/min/IP + 10/h/account on /auth/login.
Field encryption: AES-256-GCM with key_id prefix byte, key from FIELD_ENCRYPTION_KEY.
`require_permission(key)` FastAPI dependency returning 401 MFA_REQUIRED for partial sessions.
Acceptance: doc 13 AU-01..AU-05 criteria; tests for wrong password, lockout, MFA replay,
CSRF missing/mismatched, revoked session, permission denied → 403.
Stop if: you are tempted to use JWT or localStorage for auth (forbidden).
```

**Phase 1 — L1 app skeleton and queue (BE-01, BE-02)**
```text
Implement BE-01 (FastAPI factory, pydantic-settings config, error envelope doc 07 §0.1 with
request_id, /healthz, /readyz) and BE-02 (jobs table queue: enqueue(), claim with
SELECT … FOR UPDATE SKIP LOCKED, 5-min lease, max 3 attempts, worker entry point
`python -m app.jobs.worker`, handler registry keyed by job type from doc 07 §15.11).
Acceptance: two concurrent workers never process the same job (test); expired lease is reclaimed;
failed job records last_error without content text.
```

**Phase 1 — L2 frontend scaffold (FE-01)**
```text
Implement FE-01. Read doc 11 (visual identity, tokens, layouts), doc 05 §3.1, README §3.8a.
Next.js 15 App Router, TypeScript strict, Tailwind, shadcn/ui, next-intl (en, am).
Route groups (public) and (restricted)/app with separate layouts and separate design tokens.
Proxy route app/api/[...path]/route.ts forwarding to API_INTERNAL_URL, passing cookies and
X-CSRF-Token, stripping hop-by-hop headers. middleware.ts redirects unauthenticated /app/* to
/login. Create shared components DemoBanner, AiDisclaimerLabel, SourceModeBadge, StatusBadge.
Acceptance: `npm run build` passes; public pages never import from components/restricted
(add an ESLint import rule that enforces this).
Stop if: you need API types before BE-13 — use a temporary hand-typed stub ONLY in
lib/api-stub.ts, marked TODO(BE-13), and remove it in Phase 2.
```

**Phase 1 — L3 AI foundation (AI-01)**
```text
Implement AI-01. Read doc 08 §2–3, README §3.5.
Outputs: backend/app/ai/taxonomy.py (categories, context flags, versions tax-v1),
ai-eval/guidelines.md (annotation rules with examples written by the team — no real comments),
ai-eval/contrast_set.jsonl (≥ 60 team-written items covering every context flag, EN + AM),
ai-eval/download_datasets.py (fetch EDOS, AfriHate, UHH Amharic from their official sources;
never commit data; record license terms in ai-eval/DATASETS.md and flag "verify license").
Stop if: a dataset license prohibits the intended use.
```

**Phase 1 — L4 connectors and infra (OS-01, DEP-01)**
```text
Implement OS-01 (Connector ABC + URL resolver for YouTube/X/Facebook/Instagram/TikTok/Telegram
patterns per doc 09 §5) and DEP-01 (infra/docker-compose.yml with caddy, next, api, worker,
postgres pgvector image, minio + bucket init, clamav; only Caddy exposes ports).
Acceptance: resolver unit tests for ≥ 20 URL forms incl. youtu.be, shorts, &lc= comment links,
x.com/twitter.com status URLs; `docker compose up` reaches /readyz = ok.
```

**Phase 2 — contract freeze (BE-13)**
```text
Implement BE-13. Generate openapi.json from FastAPI (routers may return 501 stubs, but every
path, schema and status code in doc 07 must exist). Generate frontend/lib/api-client.ts with
openapi-typescript + a thin fetch wrapper. Add CI step "client drift check" that fails if
regenerating changes the file. Remove lib/api-stub.ts usages.
Acceptance: a script compares doc-07 path list (maintained in backend/tests/contract_paths.txt)
with openapi.json and finds zero missing paths.
```

**Phase 3 — L1 example: public reporting (BE-04, BE-05)**
```text
Implement BE-04 then BE-05. Read doc 07 §3, doc 06 §4.2–4.6, doc 12 §6, §9.
Uploads: stream to quarantine bucket, compute SHA-256 while streaming, detect type by magic bytes
(python-magic or filetype), size limits, enqueue malware_scan. Incident submission exactly per
doc 07 §3.2 including honeypot, captcha verification, consent, encryption of 🔒 fields,
reference + tracking code generation (README §3.6), Argon2id tracking hash, links normalisation,
collect_url jobs for supported links, notify_investigators job, audit incident.create.
Tracking: constant-time, dummy verify for unknown refs, same 401 for every mismatch.
Acceptance: doc 13 BE-04/BE-05 criteria; tests prove the tracking response never contains
description, links, files or contact data.
```

**Phase 3 — L2 example: evidence detail (FE-13)**
```text
Implement FE-13 (P-R07). Read doc 11 P-R07 and components EvidenceHeader, OriginalMaterialPanel,
AiAnalysisPanel, AccountPanel, ReviewForm, NotesTimeline, IntegrityPanel; doc 07 §6–9.
Three visually separated sections: "Original material", "AI interpretation", "Human review".
AiAnalysisPanel must always render AiDisclaimerLabel and limitations. AccountPanel must render
"This identifies a platform account, not a person." "Open original source" calls
POST /content-items/{id}/source-check before opening the URL in a new tab with rel=noopener
noreferrer. ReviewForm enforces rationale ≥ 20 chars and the attestation checkbox client-side
(server remains authoritative). Show loading, empty, error, success states.
Acceptance: doc 13 FE-13 criteria; Playwright component test for each state; axe has no
serious violations.
```

**Phase 3 — L3 example: classifier (AI-03, AI-04, AI-06, AI-08)**
```text
Implement AI-03, AI-04, AI-06, AI-08 in order. Read doc 08 §4–7.
Encoder: cardiffnlp/twitter-roberta-base-hate-latest pinned to a commit hash, CPU inference,
batch 32. LLM: provider interface (GeminiProvider + NullProvider), strict JSON schema output,
prompt in ai/prompts/clf-v1.txt, temperature 0, timeouts 20 s, retries 2; respect
llm_enabled_restricted (non-demo restricted content must use NullProvider when false).
Fusion and limitations exactly per doc 08. Indicators must be exact substrings of the analysed
text (validate offsets; drop invalid ones). Worker handler writes classification_runs,
classifications and calls EV-03 for auto evidence creation.
Acceptance: doc 13 criteria; unit tests with a fake provider; contrast-set smoke test runs.
Stop if: the LLM returns categories outside the taxonomy more than rarely — report it, do not
widen the enum.
```

**Phase 3 — L4 example: YouTube connector and evidence core (OS-02, OS-03, EV-01, EV-02)**
```text
Implement OS-02, OS-03, EV-01, EV-02. Read doc 09 §4–6, doc 10 §3–4.
Use only documented YouTube Data API v3 methods: comments.list, commentThreads.list, videos.list,
channels.list (key-based, no OAuth). Track quota units per call in collection_jobs.api_units_used
and refuse jobs that would exceed youtube_daily_unit_budget. Store only whitelisted fields
(doc 09 §6). Canonical JSON (sorted keys, UTF-8, no insignificant whitespace) → SHA-256;
snapshot chain_sha256; raw JSON in the raw bucket; refresh_due_at = captured_at + 29 days.
Handle commentsDisabled, 404, 403 quotaExceeded with the error codes in doc 06 §4.7.
Acceptance: tests with recorded API responses (recorded from the TEAM-OWNED test video only);
hash determinism test (same input → same hash across runs and machines).
Stop if: a needed field is not in the documented API response.
```

**Phase 4 — integration (TST-03)**
```text
Implement TST-03: Playwright E2E for the 7-step MVP workflow (doc 14 §3) twice — once using
DEMO_LOAD, once using recorded/live YouTube data for the team video (skippable via env flag
LIVE_YT=0). Use a seeded investigator with a TOTP secret from the test env to generate codes.
Assert: reference shown; job SUCCEEDED; AI disclaimer visible; decision saved; PDF downloaded and
its SHA-256 equals the hash shown in the UI; integrity verify = PASS; audit entries exist.
```

## 4. Running parallel agents without conflicts

1. **Contract first.** No parallel feature work starts before BE-13 is merged. The OpenAPI file and the generated TS client are the shared contract.
2. **One lane = one branch prefix = one directory set** (§3.1). An agent's PR that touches another lane's directories is rejected automatically. Use a CODEOWNERS file plus a CI path check.
3. **Migrations are serialised.** Only L1 creates Alembic revisions. Other lanes request schema changes through an issue. Contract changes after the freeze need agreement from both leads and a doc update (done by a human, not the agent).
4. **Regenerate the client after any router change:** `make openapi && make client`. CI fails on drift.
5. **Small PRs.** One task per PR (two only if they are tightly coupled, like EV-01 + EV-02). Merge at least every 3 hours to avoid long-lived divergence.
6. **Shared fixtures** live in `backend/tests/fixtures/` (owned by L1). Demo fixtures live in `backend/app/connectors/fixtures/` (owned by L4).
7. **Daily (or 8-hourly) integration slot.** All lanes rebase, run `docker compose up` plus TST-03, and fix breakage before new work.

## 5. Human review checklist (apply to every agent output before merge)

**Contract conformance**
- [ ] Paths, fields, status codes and error codes match doc 07 exactly; the generated client has no drift.
- [ ] Tables, columns, enums and constraints match doc 06; the migration is reversible.
- [ ] Only the assigned task ID is implemented; no unrequested features.

**Security**
- [ ] Every new restricted route has `require_permission` with the doc 07 key; an authz test was added.
- [ ] No secrets, tokens or keys in the diff (gitleaks passes); config comes from env.
- [ ] Inputs are validated by Pydantic with `extra="forbid"`; URL and file validation as in doc 12.
- [ ] No raw SQL string concatenation; no `dangerouslySetInnerHTML` without sanitisation; Markdown is rendered with a sanitiser.
- [ ] Presigned URLs ≤ 60 s; buckets private.

**Privacy and ethics**
- [ ] No content text, PII, tracking codes or filenames in logs or audit metadata.
- [ ] 🔒 fields go through encryption; decrypted only in authorised responses.
- [ ] Public routes and pages expose no restricted data (check imports and API calls).
- [ ] The AI disclaimer label is present wherever AI output appears; no automatic verdicts.
- [ ] Demo data is labelled (`is_demo`, `DEMO` source mode, banner).
- [ ] Unknown fields are null, not guessed.

**Quality**
- [ ] Tests from doc 13 exist and pass locally and in CI; acceptance criteria are listed with evidence.
- [ ] Loading, empty, error and success states exist (frontend).
- [ ] Accessibility: labels, focus order, contrast (frontend).

## 6. Verification commands

```bash
# Backend (from backend/)
uv sync                       # or: pip install -r requirements.txt
alembic upgrade head
pytest -q                     # unit + integration (uses testcontainers or compose Postgres)
pytest -q -m authz            # authorization matrix (TST-04)
python -m app.tools.check_contract   # doc-07 path list vs OpenAPI
ruff check . && mypy app

# Frontend (from frontend/)
npm ci
npm run lint
npm run typecheck
npm test                      # unit/component tests
npm run build

# Whole stack (from infra/)
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed --demo --content
curl -fsS https://localhost/api/v1/readyz

# E2E (from frontend/)
npx playwright test           # TST-03, TST-05 (axe)

# AI evaluation (from repo root)
python ai-eval/run_eval.py --suite smoke   # TST-06; full suite: --suite full
```

## 7. Environment variables (`infra/.env.example`)

```dotenv
# ---- Core ----
APP_ENV=local                       # local | demo | production
PUBLIC_BASE_URL=https://localhost
API_INTERNAL_URL=http://api:8000
LOG_LEVEL=INFO

# ---- Database ----
DATABASE_URL=postgresql+psycopg://safevoice:CHANGE_ME@postgres:5432/safevoice
POSTGRES_PASSWORD=CHANGE_ME

# ---- Object storage (S3-compatible) ----
S3_ENDPOINT_URL=http://minio:9000
S3_REGION=us-east-1
S3_ACCESS_KEY_ID=CHANGE_ME
S3_SECRET_ACCESS_KEY=CHANGE_ME
S3_BUCKET_QUARANTINE=quarantine
S3_BUCKET_EVIDENCE=evidence
S3_BUCKET_RAW=raw
S3_BUCKET_REPORTS=reports
S3_BUCKET_PUBLIC_MEDIA=public-media
S3_PRESIGN_TTL_SECONDS=60

# ---- Crypto / sessions ----
FIELD_ENCRYPTION_KEY=base64:CHANGE_ME_32_BYTES     # AES-256-GCM key; generate with `python -m app.tools.genkey`
FIELD_ENCRYPTION_KEY_ID=1
SESSION_PEPPER=CHANGE_ME_RANDOM_64                 # HMAC pepper for session token & IP hashing
SESSION_IDLE_MINUTES=30
SESSION_ABSOLUTE_HOURS=12
COOKIE_SECURE=true

# ---- Anti-abuse ----
CAPTCHA_PROVIDER=altcha                            # altcha (self-hosted proof-of-work) | turnstile
ALTCHA_HMAC_KEY=CHANGE_ME
TURNSTILE_SECRET_KEY=

# ---- Malware scanning ----
CLAMAV_HOST=clamav
CLAMAV_PORT=3310

# ---- OSINT connectors ----
YOUTUBE_API_KEY=CHANGE_ME
X_BEARER_TOKEN=                                     # empty = X connector unavailable
# Feature flags such as x_connector_enabled live in system_settings, not env.

# ---- AI ----
LLM_PROVIDER=gemini                                 # gemini | none
GEMINI_API_KEY=
LLM_MODEL=                                          # set to a current model ID from the provider docs
ENCODER_MODEL=cardiffnlp/twitter-roberta-base-hate-latest
ENCODER_MODEL_REVISION=                             # pin a commit hash
EMBEDDING_MODEL=                                    # see doc 08 §9
EMBEDDING_DIM=384
HF_HOME=/models

# ---- Email (optional, D-09) ----
SMTP_URL=

# ---- Demo ----
SEED_ADMIN_EMAIL=admin@example.org
SEED_ADMIN_PASSWORD=CHANGE_ME_LONG
```

Rules: `.env` is never committed. The demo host uses distinct keys from local development. `FIELD_ENCRYPTION_KEY` is backed up offline separately from database backups; without it, encrypted fields are unrecoverable.

## 8. Common AI-agent failure modes on this project (and prevention)

| Failure mode | Symptom | Prevention |
|--------------|---------|-----------|
| Fabricated API fields | The connector reads e.g. `authorLocation` or `email`, which the API doesn't return | Rules §3–4; connector tests use **recorded real responses** from the team video only; PRs that add fields not in doc 09 §6 are rejected |
| Mock data leaking into production paths | `if not data: return SAMPLE_COMMENTS` | Rules §7; CI greps for `SAMPLE_`, `mock`, `faker` outside `tests/` and `connectors/fixtures/`; the DEMO banner reveals leaks during review |
| Skipped auth checks | A new router without `require_permission` | Authz matrix test (TST-04) auto-discovers every route from OpenAPI and fails if one is not in the matrix |
| Hard-coded keys | `YOUTUBE_API_KEY = "AIza…"` | gitleaks pre-commit + CI; rules §5 |
| Over-scoping | The agent builds a Telegram connector or a CMS while on another task | Rules §1; one task per PR; reviewers reject unrelated files |
| Silent contract "fixes" | Renamed fields, changed status codes | Generated-client drift check; contract path test; rules §2 |
| Weakening tests to pass | Assertions removed, `skip` added | Review checklist; CI reports the skip count; no new skips without an approving comment |
| Logging sensitive data | `logger.info(request.json())` | Logging filter that drops body fields; grep CI rule for `request.json()` in log calls; review |
| Overconfident AI text | UI says "Harassment detected" | Fixed `AiDisclaimerLabel`; copy reviewed against doc 11 wording |
| Unbounded scans | Scan loops through all comments of a huge video | `max_comments` hard cap 10,000 enforced in the service and tested |
| Translation hallucination | The agent auto-writes Amharic content | Rules §3: Amharic text comes only from human translators; agents may add keys to `am.json` only with an `[[TODO-AM]]` value |
| Copying real abusive content into fixtures or tests | Real comments from datasets used in UI fixtures | Rules §7: fixtures are team-written; datasets are used only inside `ai-eval/` and never committed |


---

## 9. Live Screen Recording & Brand Identity Addendum

- `S3_BUCKET_RECORDINGS=recordings` is added to `infra/.env.example` and `minio-init`.
- `Caddyfile` includes `Permissions-Policy "display-capture=(self), camera=(), microphone=(), geolocation=()"`.
- Agents implementing `REC-01..03` must ensure original recordings are never overwritten, OCR uncertainty is preserved, and `LiveCaptureStudio` handles permission denial, stream termination, and unsupported browsers cleanly.
