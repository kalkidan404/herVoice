# Document 4 — Non-Functional Requirements

> Related: [README](README.md) · [02 SRS](02-software-requirements-specification.md) · [03 Functional requirements](03-functional-requirements.md) · [05 Architecture](05-system-architecture.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [11 UI/UX](11-ui-ux-page-and-component-specification.md) · [12 Security & privacy](12-security-and-privacy-specification.md) · [16 Testing & deployment](16-testing-and-deployment-plan.md)

Each NFR has a **measurable target**, a **verification method** (T = automated test, I = inspection/review, D = demonstration, A = analysis/measurement) and the **tasks** that implement or verify it. MUST/SHOULD follows doc 14. Targets marked *(prod)* apply after the hackathon, on the production-oriented deployment.

Reference device and network for performance targets: a mid-range Android phone (4× CPU slowdown in Lighthouse) on **"Slow 4G"** throttling (≈ 1.6 Mbps down, 150 ms RTT). Ethiopian mobile connectivity can be intermittent, so the public site is designed for this profile.

## 1. Performance

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-01 | Public page load (P-01…P-08, P-13) | LCP < 2.5 s, CLS < 0.1, INP < 200 ms at p75 on the reference profile; Lighthouse performance ≥ 85 | A (Lighthouse CI on 5 pages) | FE-02…FE-07, TST-05 | MUST |
| NFR-02 | Public page weight | ≤ 300 KB transferred (compressed) on first load excluding fonts; the Ethiopic font is subset and loaded only for the `am` locale or when Ethiopic text is present | A | FE-01 | MUST |
| NFR-03 | Public API read latency (07 §12) | p95 < 300 ms server-side at 20 req/s | A (k6/Locust) | BE-03 | SHOULD |
| NFR-04 | Restricted API latency (list/detail endpoints) | p95 < 500 ms with 10k content items and 1k evidence records | A | BE-06…BE-10 | MUST |
| NFR-05 | Incident submission | `POST /incidents` p95 < 1 s (excluding upload transfer time) | A | BE-05 | MUST |
| NFR-06 | Single-URL collection end-to-end (collect + extract + classify) | < 60 s for one YouTube comment, encoder + LLM (FR-E2E-01) | D, T | OS-02, AI-08 | MUST |
| NFR-07 | Classification throughput (encoder, CPU, 4 vCPU) | ≥ 20 items/s batched for the English encoder; a scoped scan of 2,000 comments fully classified in < 10 min with the LLM in batches of 32 (or < 3 min encoder-only) | A (benchmark script) | AI-03, AI-08 | MUST |
| NFR-08 | Assistant first token | < 3 s p95 (time-to-first-token); the emergency card < 500 ms (no LLM) | A | AI-10 | MUST |
| NFR-09 | PDF report generation | < 30 s for a report with 20 evidence items and 20 screenshots | A | EV-07 | MUST |

## 2. Scalability and capacity

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-10 | Data volume on a single host | 100k content items, 10k evidence records, 50 GB of files with no schema change; indexes per doc 06 | A (seeded load test) | DB-03, DB-04 | SHOULD |
| NFR-11 | Horizontal worker scaling | Multiple worker replicas claim jobs safely (`SKIP LOCKED`); no job runs twice concurrently | T (2-worker concurrency test) | BE-02 | MUST |
| NFR-12 | Concurrent restricted users | 20 concurrent investigators without degradation beyond NFR-04 | A | — | SHOULD *(prod)* |
| NFR-13 | External quota protection | YouTube usage never exceeds `youtube_daily_unit_budget`; X spend never exceeds `x_monthly_budget_usd` | T | OS-02, OS-05 | MUST |

## 3. Availability and reliability

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-14 | Demo-day availability | Zero unplanned downtime during the demo window. A demo-mode fallback is ready (labelled) | D (rehearsal) | DEP-03, DEP-04 | MUST |
| NFR-15 | Production availability | 99.5% monthly for public pages; 99% for the restricted app | A | DEP *(prod)* | FUTURE |
| NFR-16 | Job resilience | Jobs retry ≤ 3 times with exponential backoff; leases expire after 5 min; failures are surfaced in the job monitor with `last_error` | T | BE-02 | MUST |
| NFR-17 | Graceful degradation | LLM down → encoder-only classification (`is_partial`) and assistant fallback passages. YouTube down → job `FAILED` with code; the UI stays usable. ClamAV down → uploads stay `PENDING` (never marked CLEAN) | T (fault injection) | AI-06, AI-10, SEC-02 | MUST |
| NFR-18 | Backups | Daily `pg_dump` + object-store sync; restore tested once before the demo. *(prod)*: PITR with RPO ≤ 15 min, RTO ≤ 4 h | D | DEP-03 | MUST (daily) |
| NFR-19 | Data durability of evidence | No evidence object is deleted except by the retention/deletion job, and each deletion is audited | T, I | SEC-06 | MUST |

## 4. Security (summary; full specification in doc 12)

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-20 | Transport security | TLS 1.2+ only, HSTS (max-age ≥ 1 year), A rating on an SSL test | A | SEC-05, DEP-01 | MUST |
| NFR-21 | Authentication | Argon2id passwords; mandatory TOTP MFA for all restricted users; lockout after 5 failures | T | AU-01…AU-05 | MUST |
| NFR-22 | Authorisation | 100% of restricted endpoints are covered by the authz matrix test (every role × endpoint); deny by default | T | AU-04, TST-04 | MUST |
| NFR-23 | Encryption at rest | 🔒 fields (doc 06) are AES-256-GCM encrypted; buckets use SSE; database volume encrypted *(prod)* | I, T | SEC-01 | MUST |
| NFR-24 | Web security headers | CSP without `unsafe-inline` for scripts (nonces), `X-Frame-Options: DENY` / `frame-ancestors 'none'`, `Referrer-Policy: no-referrer`, `Permissions-Policy` disabling camera, mic and geolocation | A (header scan) | SEC-05 | MUST |
| NFR-25 | OWASP Top 10 | Zero high or critical findings from an OWASP ZAP baseline scan and dependency audits (`pip-audit`, `npm audit`) at release | A | TST-04, DEP-02 | MUST |
| NFR-26 | Upload safety | 100% of uploads scanned before becoming visible; magic-byte validation; no file served from the app origin (presigned storage URLs only, with `Content-Disposition: attachment` for non-images) | T | SEC-02, BE-04 | MUST |
| NFR-27 | Abuse resistance | Rate limits per doc 07/12 enforced; a tracking-code brute-force of 10^4 attempts from one IP is blocked within the first 5 per minute | T | SEC-03 | MUST |
| NFR-28 | Audit completeness | 100% of actions listed in doc 12 §8 produce an audit entry; the hash chain verifies | T | SEC-04 | MUST |

## 5. Privacy and data protection

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-29 | Data minimisation | Non-abusive, non-evidence content purged after 7 days; no assistant conversation stored; no raw IPs stored (HMAC only) | T, I | SEC-06, AI-10 | MUST |
| NFR-30 | No PII in logs | Zero matches for emails, phone numbers, descriptions or content text in application logs during the E2E test run (automated grep with seeded canary values) | T | BE-01, TST-04 | MUST |
| NFR-31 | Retention schedule enforced | Every row in doc 06 §8 enforced by `retention_sweep`; a simulated-clock test covers each rule | T | SEC-06 | MUST |
| NFR-32 | Deletion requests | Approved deletions executed within 7 days (aligned with the 7-day YouTube user-deletion rule); legal holds are respected | T, I | SEC-06 | MUST |
| NFR-33 | Consent | 100% of incidents store `consent_version` + `consent_given_at`; the privacy notice is versioned and reachable from the form | T | SEC-07 | MUST |
| NFR-34 | Cross-border processing control | With `llm_enabled_restricted=false`, no restricted (non-demo) content leaves the host (verified by an egress allow-list + a unit test of the gating) | T | AI-04, AI-06 | MUST |
| NFR-35 | Privacy-preserving analytics | No third-party trackers or analytics cookies on public pages; at most self-hosted cookieless aggregate counts | I | FE-01 | MUST |

## 6. Accessibility

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-36 | Conformance | WCAG 2.2 Level AA for all public pages; AA for restricted pages *(SHOULD at the hackathon)* | A (axe-core: 0 critical/serious) + manual keyboard and screen-reader pass (NVDA or TalkBack) on P-01, P-03, P-09, P-11 | TST-05, FE-17 | MUST |
| NFR-37 | Contrast | Text ≥ 4.5:1, large text and UI components ≥ 3:1, in both colour themes | A | FE-01 | MUST |
| NFR-38 | Keyboard | All functionality operable by keyboard; visible focus (≥ 2 px, AA contrast); skip link; no keyboard traps | T (Playwright keyboard script) | FE-17 | MUST |
| NFR-39 | Forms | Every field has a label, errors are announced (`aria-live`) and linked to the field (`aria-describedby`), and the report form preserves input on error | T | FE-08 | MUST |
| NFR-40 | Target size and motion | Touch targets ≥ 24×24 CSS px (WCAG 2.5.8), ≥ 44 px for primary actions; respects `prefers-reduced-motion` | I | FE-01 | MUST |
| NFR-41 | Plain language | Public content at roughly grade 8 reading level (English); avoid jargon; glossary links for terms like "doxxing" | I (content review) | DB-07 | MUST |

## 7. Usability and trauma-informed design

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-42 | Report completion | A first-time user completes the report form in ≤ 5 min on mobile (moderated test, n ≥ 5); ≥ 80% task success | D (usability test) | FE-08 | SHOULD |
| NFR-43 | Trauma-informed copy | No blaming phrasing ("why didn't you…"); every optional field labelled optional; an explanation for each sensitive field; reviewed against the doc 11 copy checklist | I | FE-08, FE-09 | MUST |
| NFR-44 | Quick exit | Available on every public page within one tap/click, plus `Esc` × 2; works in < 300 ms | T | FE-17 | MUST |
| NFR-45 | Investigator efficiency | Reviewing one evidence item (open → decide) takes ≤ 3 min for a trained user in the rehearsal; the original, AI panel and account panel are visible without page changes at a width of 1280 px | D | FE-13 | SHOULD |
| NFR-46 | Consistent states | Every page implements loading (skeleton), empty, error (with retry) and success states | I (checklist per page) | FE-* | MUST |
| NFR-47 | Visual separation of claim types | Original / AI / human / allegation blocks use distinct labels **and** icons (not colour alone) | I | FE-13, EV-07 | MUST |

## 8. Internationalisation and localisation

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-48 | UI string externalisation | 100% of UI strings in `messages/{locale}.json` (next-intl); no hard-coded strings (lint rule) | T (lint) | FE-01 | MUST |
| NFR-49 | Locales | `en` complete; `am` UI strings (D-07) | I | FE-01 | SHOULD |
| NFR-50 | Ethiopic script support | Noto Sans Ethiopic is used for UI and PDFs; all Ethiopic characters used in the seed content render without tofu; correct line-breaking at the Ethiopic word separator `፡` and spaces | T (visual snapshot), I | FE-01, EV-07 | MUST |
| NFR-51 | Text direction | LTR only (Amharic, Oromo, Tigrinya and English are LTR); no RTL support needed | — | — | — |
| NFR-52 | Dates and numbers | ISO dates in data; UI dates displayed in the `Africa/Addis_Ababa` timezone (EAT, UTC+3) with an explicit "EAT" label; reports show both UTC and EAT. Ethiopian calendar display: FUTURE | T | FE-01, EV-07 | MUST |
| NFR-53 | Unicode handling | Content is stored as UTF-8 exactly as received; hashing is done over canonical UTF-8 bytes (no NFC normalisation of originals) | T | EV-01 | MUST |

## 9. Low bandwidth and mobile-first

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-54 | Mobile-first layout | All public pages usable at a 320 px width with no horizontal scroll; layouts are designed at 360 px first | T (Playwright viewport screenshots) | FE-02…FE-09 | MUST |
| NFR-55 | Server-rendered content | Public content pages are readable with JavaScript disabled (SSR/ISR) | T | FE-02…FE-07 | MUST |
| NFR-56 | Resilient uploads | Uploads show progress, can be retried per file, and a failed upload does not lose the other form data | T | FE-08 | MUST |
| NFR-57 | Images | Responsive images (AVIF/WebP, `srcset`), lazy-loaded below the fold; no autoplay video | I | FE-02 | MUST |
| NFR-58 | Offline-friendly guides | Guide pages printable; *(SHOULD)* cached by a service worker for offline reading | I | FE-05 | SHOULD |

## 10. Maintainability and portability

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-59 | Modularity | The layer rule `routers → services → models/connectors/ai` is enforced (import-linter contract in CI); connectors never write to the DB | T | BE-01, DEP-02 | MUST |
| NFR-60 | Test coverage | Backend line coverage ≥ 70% overall, ≥ 90% for `evidence/`, `security/` and `services/review_service`; the frontend has component tests for forms | A (coverage report) | TST-01, TST-02 | MUST |
| NFR-61 | Typing and linting | Python: `ruff` + `mypy --strict` on `app/`. TS: `strict: true`, ESLint, zero errors in CI | T | DEP-02 | MUST |
| NFR-62 | API contract | The generated OpenAPI matches doc 07 (contract tests); the TS client is regenerated in CI and type-checks | T | BE-13, TST-02 | MUST |
| NFR-63 | Migrations | Every schema change is an Alembic migration; `alembic upgrade head` from empty and downgrade by one both succeed in CI | T | DB-01, DEP-02 | MUST |
| NFR-64 | Configuration | 100% of environment-specific values are env vars documented in `.env.example`; no secrets in the repo (secret scanning in CI) | T | DEP-01, DEP-02 | MUST |
| NFR-65 | Portability | The full stack starts with `docker compose up` on any Linux/macOS host with Docker; cloud-neutral (S3 API, standard Postgres) | D | DEP-01 | MUST |
| NFR-66 | Reproducible AI | Model revisions pinned (HF commit hash); prompts versioned in the repo; `classification_runs` records versions | I | AI-03, AI-04 | MUST |
| NFR-67 | Documentation | README per service, ADRs for decisions changing README §4, and the runbook (DEP-04) | I | DEP-04 | MUST |

## 11. Observability

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-68 | Structured logs | JSON logs with `request_id`, route, status and latency; correlation between API and worker via `job_id` | I | BE-01, BE-02 | MUST |
| NFR-69 | Health checks | `/healthz` (liveness) and `/readyz` (DB, storage, ClamAV) respond in < 200 ms; used by the Compose healthchecks | T | BE-01, DEP-01 | MUST |
| NFR-70 | Operational metrics | Admin settings page shows: job counts by status, failed jobs in 24 h, YouTube units used, X spend, LLM error rate, assistant emergency triggers (counts only) | D | BE-12, FE-15 | MUST |
| NFR-71 | Alerting | Integrity FAIL, audit chain break and repeated job failures create admin notifications; *(prod)* plus external alerting | T | EV-05, SEC-04 | MUST |

## 12. Legal, compliance and platform terms

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-72 | YouTube Developer Policies | 0 YouTube API text/raw records older than 30 days without refresh (daily check query); no scraping; no audiovisual download | T (simulated clock), I | OS-07 | MUST |
| NFR-73 | X Developer terms | Deleted posts are handled like YouTube (refresh → `SOURCE_UNAVAILABLE` → purge platform text); exact obligations *verify* against the X Developer Agreement | I | OS-05 | SHOULD |
| NFR-74 | Ethiopia PDP Proclamation 1321/2024 | Consent, purpose limitation, data subject rights (access/deletion), security safeguards, controller registration via the partner (D-02), cross-border transfer basis (D-03). Legal review sign-off before real data | I (legal checklist, doc 12 §11) | SEC-07 | MUST before production |
| NFR-75 | Hate speech and computer crime law awareness | The platform does not make legal determinations under Proclamation 1185/2020 or computer crime law; reports carry the disclaimer | I | EV-07 | MUST |
| NFR-76 | Licences | Third-party models and datasets used per their licences; licences recorded in `MODEL_CARD.md`; unconfirmed dataset licences block redistribution of derived weights | I | AI-07 | MUST |
| NFR-77 | Truthful demo | 100% of `DEMO` items display the demo banner/badge and watermark; no demo item can be mixed into a real report | T | OS-06, EV-07 | MUST |

## 13. AI-specific requirements

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-78 | Human in the loop | 0 code paths where AI output sets `RELEVANT_EVIDENCE`/`REJECTED`, changes incident status, or appears on a public route | T, I | EV-04, TST-04 | MUST |
| NFR-79 | Explainability | 100% of abusive predictions include ≥ 1 indicator span that exists in the text (offsets valid) and an explanation ≤ 600 chars | T | AI-06 | MUST |
| NFR-80 | English performance threshold for auto-detection | On the English held-out set (EDOS sample + contrast set): binary abusive vs non-abusive macro-F1 ≥ 0.75 and precision ≥ 0.75 at `abuse_threshold`. If not met, auto-creation of `NEWLY_DETECTED` is disabled and all items are queued unranked | A (AI-07 report) | AI-07 | MUST |
| NFR-81 | Context robustness | On the contrast set, false-positive rate for `VICTIM_TESTIMONY`, `EDUCATIONAL_DISCUSSION` and `QUOTED_ABUSE` items ≤ 25%, reported per flag | A | AI-01, AI-07 | MUST (report); target SHOULD |
| NFR-82 | Language claims | A language is labelled "supported" only with measured macro-F1 ≥ 0.70 on ≥ 150 labelled items; otherwise "experimental" or "not evaluated" | I | AI-07 | MUST |
| NFR-83 | Bias evaluation | Report per-language and per-context-flag error rates, plus a check for over-flagging of text that mentions women in neutral contexts (≥ 30 neutral items) | A | AI-07 | MUST |
| NFR-84 | Calibration honesty | Confidence is labelled "model score", not probability; LLM self-reported confidence is flagged as such (`LLM_SELF_REPORTED_CONFIDENCE`) | I | AI-06 | MUST |
| NFR-85 | Assistant safety | Emergency recall 100% on the 20-prompt emergency set; 0 fabricated organisations or phone numbers across the 50-prompt evaluation set (manual review) | A | AI-10 | MUST |
| NFR-86 | Regression gate | A CI smoke evaluation (≥ 50 fixed items) fails the build if macro-F1 drops by more than 0.05 from the recorded baseline | T | TST-06 | SHOULD |

## 14. Data integrity

| ID | Requirement | Target | Verify | Tasks | Pri |
|----|-------------|--------|--------|-------|-----|
| NFR-87 | Immutability | UPDATE/DELETE on `content_snapshots` (except the permitted purge columns), `evidence_status_history` and `audit_logs` are rejected by DB triggers | T | DB-04, DB-06 | MUST |
| NFR-88 | Hash correctness | SHA-256 values are reproducible with an independent tool (`sha256sum` on downloaded files; a documented canonicalisation for JSON, doc 10 §4) | T | EV-01 | MUST |
| NFR-89 | Chain integrity | The snapshot chain and audit chain verify end-to-end; a single modified row is detected and its position reported | T | EV-05, SEC-04 | MUST |
| NFR-90 | Referential integrity | All FKs enforced in the DB; no orphan files (nightly check: `stored_files` without a reference older than 24 h → purge if quarantine, flag otherwise) | T | DB-03, SEC-06 | MUST |
| NFR-91 | Time accuracy | Server clocks are NTP-synchronised (drift < 1 s); all timestamps are UTC `timestamptz` | I | DEP-01 | MUST |
| NFR-92 | Report reproducibility | `report_items.manifest_sha256_at_generation` freezes the manifest; regenerating a report shows any changes since | T | EV-07 | MUST |


---

## NFR Addendum — Live Screen Recording & Automated Extraction

| ID | Requirement | Target / Constraint | Verification | Priority |
|---|---|---|---|---|
| NFR-REC-01 | Browser compatibility | Desktop browsers supporting `getDisplayMedia` + `MediaRecorder` (Chrome, Edge, Firefox); explicit unsupported-browser fallback message on mobile/unsupported clients | Browser compatibility unit/E2E check | MUST |
| NFR-REC-02 | Chunk upload resilience | Bounded chunk size, ordered sequence numbers, idempotent retry, and recovery without duplicate chunks | Chunk retry & dedup integration tests | MUST |
| NFR-REC-03 | Integrity & non-overwriting | Original recording SHA-256 computed server-side; derivatives/frames stored separately; reports distinguish file integrity from source authenticity and legal admissibility | Hash verification & tamper tests | MUST |
| NFR-REC-04 | Privacy & log hygiene | No OCR text, transcript text, or recording filenames in application logs or audit metadata; log session/frame IDs only | Log redaction & audit tests | MUST |
