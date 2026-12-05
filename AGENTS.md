# AGENTS.md — Binding rules for any AI coding agent in this repository

## 0. Read first
- Note: `project-docs/README.md` was not included in the supplied documentation package; canonical roles, permissions, status enums, identifiers, table names, page IDs and task IDs are sourced from `project-docs/06-database-schema-and-erd.md`, `07-api-specification.md`, `11-ui-ux-page-and-component-specification.md`, `13-development-task-breakdown.md`, and `14-mvp-scope-and-prioritization.md`.
- Read the documents referenced by your task in `project-docs/13-development-task-breakdown.md`.
- Preserve the original baseline in Git commit `797f1c4`. Only update `project-docs/` for explicitly approved feature/brand directives.

## 1. Scope discipline
- Implement documented requirements including the approved **Continuous Screen Recording & Automated Evidence Capture** feature and **Final Visual Brand Identity** (Warm Oxblood Burgundy `#59171B` + Peach Cream `#FED7B8` + Terracotta gradients, plus Dark palette `#200508` + `#8C484E`).
- SHOULD tasks (AI-05, OS-05, EV-06, FE-16, BE-11) are only started when explicitly requested.

## 2. Contracts are fixed
- Database: follow `06-database-schema-and-erd.md` (including recording session/frame/transcript/bookmark extensions) exactly. Schema changes happen ONLY through Alembic migrations in `backend/alembic/`. Never use `Base.metadata.create_all()` in production.
- API: follow `07-api-specification.md` (including live capture/recording endpoints) exactly (paths, methods, field names, error envelope, status codes).
- Frontend must call the API only through the generated client in `frontend/lib/api-client.ts` (regenerated from OpenAPI). Do not hand-write duplicate request types.

## 3. Truthfulness
- Never invent platform API capabilities, endpoints, fields, quotas or prices. Use only what is documented in `09-osint-collection-strategy.md`.
- Never invent statistics, organisations, phone numbers, case studies, quotations or sources. Public content comes only from the seed files prepared in DB-07.
- Unknown values are `null`. Never fill in guessed timestamps, usernames, OCR text, or IDs.

## 4. Lawful collection only
- Never scrape. No headless-browser fetching of platform pages, no HTML parsing of platform sites, no unofficial/undocumented endpoints, no third-party scraping services.
- Only the connectors defined in doc 09: YouTube Data API v3, X API v2 (only if enabled), Manual Capture, Live Screen Recording (explicitly user-initiated via browser `getDisplayMedia`), Demo.
- Never bypass authentication, rate limits, privacy settings or platform protections.

## 5. Security and privacy (never violate)
- No secrets in code, tests, fixtures, logs or commit messages. Read them from environment variables via `backend/app/config.py`. Use `.env.example` for placeholders only.
- Every restricted endpoint must use the `require_permission(...)` dependency with the permission key from doc 07. No endpoint may be added without an explicit permission decision.
- Restricted data (incidents, content items, accounts, classifications, evidence, recordings, frames, transcripts, notes, reports, audit logs) must never be returned by any `/public/*` route or rendered in any `(public)` page.
- Fields marked 🔒 in doc 06 must go through the field-encryption service (SEC-01).
- Never log request bodies, content text, contact details, tracking codes, passwords, tokens, OCR text, or file names. Log IDs only.
- Every sensitive action listed in doc 12 §8 (and recording lifecycle events) must call `audit_service.record(...)`.
- Files: validate by magic bytes, store under random keys, never trust client MIME or filename.

## 6. AI output labelling
- Every UI element, API response and PDF section that shows an AI classification must include the fixed label: "AI detection — requires human review. Not a finding of wrongdoing."
- Never remove, shorten or hide this label. Never present AI output as a verdict.
- Never auto-set an evidence record to RELEVANT_EVIDENCE or REJECTED; only a human review can.

## 7. Demo data
- Demo fixtures are synthetic and team-written. Every demo row has `is_demo=true` and `source_mode='DEMO'`. Fake IDs use the patterns `UC_DEMO_...` and `@demo_account_..`.
- Never use mock data in non-test production code paths. The only allowed source of demo data is `DemoConnector` and `DB-07` seed scripts.
- Any view showing DEMO data must render the red DemoBanner component.

## 8. Tests are part of the task
- Every task ships with the tests listed in its "Testing requirements" in doc 13.
- Run before declaring done:
  backend: `alembic upgrade head && pytest -q`
  frontend: `npm run lint && npm run typecheck && npm test`
  e2e (when relevant): `npx playwright test`
- A task is not done until its acceptance criteria in doc 13 are demonstrably met.

## 9. When to stop and ask
Stop and report (do not guess) when: a contract seems wrong or incomplete; a dependency is missing; an external API behaves differently from doc 09; a test cannot pass without weakening a security rule.
