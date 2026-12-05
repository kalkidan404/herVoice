# Document 3 — Complete Functional Requirements

> Related: [README (vocabulary, page IDs, task IDs)](README.md) · [01 PRD](01-product-requirements-document.md) · [02 SRS](02-software-requirements-specification.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [10 Evidence workflow](10-evidence-preservation-and-verification-workflow.md) · [11 UI/UX](11-ui-ux-page-and-component-specification.md) · [13 Tasks](13-development-task-breakdown.md) · [14 MVP scope](14-mvp-scope-and-prioritization.md)

## How to read this document

Each requirement has this form:

- **ID:** `FR-{module}-{nn}`, where module codes are from README §3.1.
- **Actor:** a role key from README §3.2. `system` means an automatic action.
- **Priority:** **MUST** (hackathon MVP), **SHOULD** (after the core is done), or **FUTURE**. Doc 14 is consistent with these values.
- **Acceptance criteria (AC):** testable statements. Given/When/Then is used where helpful.
- **Trace:** API section in doc 07 (`07 §x.y`), tables from doc 06, page IDs and task IDs (README §3.8a/§3.8b).

"Shown" means rendered in the UI. "Returned" means present in the API response.

---

## E2E — The MVP investigation workflow (top-level requirement)

### FR-E2E-01 — Complete 7-step investigation workflow · MUST
**Actor:** investigator (plus system).
**Description:** One content item goes through all seven steps, entirely through the UI, with no manual database edits:

1. It enters the system, either from a reporter link or an investigator URL.
2. The content and the public account information are extracted.
3. AI analyses it.
4. The original material and metadata are stored.
5. A reviewer examines the result.
6. The reviewer records a decision.
7. A structured PDF evidence report is generated.

```mermaid
flowchart LR
    S1[1 Enter<br/>FR-G-02 / FR-H-01] --> S2[2 Extract<br/>FR-I-01 · FR-K-01] --> S3[3 Analyse<br/>FR-J-01] --> S4[4 Store<br/>FR-L-01 · FR-L-02]
    S4 --> S5[5 Examine<br/>FR-M-02] --> S6[6 Decide<br/>FR-M-04] --> S7[7 Report<br/>FR-N-01]
```

**AC:**
1. **Given** a public YouTube comment URL, **when** an investigator submits it on P-R08 (or a reporter submits it on P-09), **then** within 60 s a `content_items` row exists with `source_mode=API_LIVE`, an author `public_accounts` row, a `content_snapshots` row with `canonical_sha256`, and a `classifications` row.
2. An evidence record exists, created automatically if the item is classified as abusive (`NEWLY_DETECTED`) or created manually (`PENDING_REVIEW`).
3. The investigator can claim the record, open the source (logged), attach a screenshot, and record `RELEVANT_EVIDENCE` with a rationale.
4. The investigator can generate a PDF. It downloads, contains every section in FR-N-02, and its SHA-256 matches `reports.pdf_sha256`.
5. `POST /evidence/{id}/verify-integrity` returns `PASS`.
6. The audit log contains, in order: `collection.start`, `evidence.view`, `evidence.claim`, `content.source_check`, `evidence.review`, `report.generate`, `report.download`. `POST /admin/audit-logs/verify-chain` returns PASS.
7. The same flow works with `DEMO_LOAD` fixtures. Every screen then shows the demo banner, and the PDF is watermarked "DEMONSTRATION".

**Trace:** 07 §3, §5–§10 · all investigation tables · P-R08, P-R06, P-R07, P-R09 · automated test **TST-03**.

---

## A — Home page (P-01)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-A-01 | The home page explains TFGBV in plain language (≤ 120 words), using the UN Women definition | public | MUST | Text present in `en`. The definition links to its source | 07 §12.9 · P-01 · FE-02 |
| FR-A-02 | Introduces the platform and "how it works" in 3–4 steps (Learn → Report → Review by humans → Support), including that AI only assists | public | MUST | The section names human review explicitly. It links to P-13 | P-01, P-13 · FE-02 |
| FR-A-03 | Shows 3–5 sourced statistics from `home_stats` | public | MUST | Each number shows its source title and link and its year. A stat without `source_url` is not rendered (enforced server-side) | 07 §12.9 · `system_settings` · FE-02, DB-07 |
| FR-A-04 | Shows up to 3 featured case studies (Ethiopia first) | public | MUST | Only `PUBLISHED` + `featured=true` items. Content warnings are shown on the cards | 07 §12.9 · `case_studies` · FE-02 |
| FR-A-05 | Links to the education topics (cards) | public | MUST | 10 topic cards. Unpublished topics appear as "coming soon" (not clickable) | 07 §12.1 · FE-02 |
| FR-A-06 | A prominent "Report an incident" call to action, above the fold on mobile | public | MUST | Visible without scrolling at 360×640 | P-01 · FE-02 |
| FR-A-07 | A support-resources strip with emergency contacts (`is_emergency=true`) | public | MUST | Shows police 991 (FCDO-sourced) with a source link. Hidden if `last_verified_at` > 12 months | `resources` · FE-02 |
| FR-A-08 | Quick-exit control on all public pages | public | MUST | Clicking it or pressing `Esc` twice replaces the location with a neutral site (configurable) and uses `location.replace` so that Back does not return to the site | FE-17 |
| FR-A-09 | Language switcher (English / Amharic UI strings) | public | SHOULD | The switch keeps the current route. Missing Amharic content falls back to English with a notice | FE-01 · D-07 |

## B — Awareness and education (P-02, P-03)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-B-01 | An index lists all 10 topics (README `topic_key` list, doc 06 §5.1) | public | MUST | 10 cards. Published ones link to P-03 | 07 §12.1 · FE-03 |
| FR-B-02 | Each topic page renders the 9 required sections in order: definition, explanation, how it happens, examples, warning signs, consequences, what you can do, how to preserve evidence, where to get help | public | MUST | Publishing is rejected by the API if any section is empty (07 §13). The page renders section headings with anchor links | 07 §12.2, §13 · `education_topics` · BE-11, FE-03 |
| FR-B-03 | **At least 3 topics are fully written** for the hackathon: `online_sexual_harassment`, `cyberstalking`, `sextortion` (recommended) | admin (content team) | MUST | 3 topics `PUBLISHED`, each with ≥ 1 source and `last_reviewed_at` | DB-07 |
| FR-B-04 | The remaining 7 topics are published | admin | SHOULD | All 10 `PUBLISHED` | DB-07, FE-16 |
| FR-B-05 | Examples are realistic but invented scenarios, labelled "Illustrative example". They contain no real names, handles or reproduced abuse | admin | MUST | Each example block shows the label. Reviewed by a second person | 01 §6.2 |
| FR-B-06 | Topic pages link to related safety guides and resources, and offer "Ask the assistant about this" | public | MUST | Links resolve. The assistant opens prefilled with the topic name | P-03, P-07 · FE-03 |
| FR-B-07 | Optional content warning shown at the top of the page | public | MUST | If `content_warning` is set, it renders before the content | FE-03 |
| FR-B-08 | Amharic versions of topics | admin | FUTURE (SHOULD if D-07) | Pages linked by `translation_group_id` | `education_topics.locale` |

## C — Real Stories, Real Impact (P-04, P-05)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-C-01 | The index, titled "Real Stories, Real Impact", lists published case studies ordered ETHIOPIA → AFRICA → INTERNATIONAL, then featured, then most recent | public | MUST | Order verified by test with seeded rows | 07 §12.5 · FE-04 |
| FR-C-02 | Filters: region scope, TFGBV type, platform | public | SHOULD | Query parameters reflected in the URL | 07 §12.5 · FE-04 |
| FR-C-03 | The case page shows: title, country, background, what happened, TFGBV types, platforms (if documented), impact, response/outcome (or "Not publicly documented"), lessons learned, prevention info, sources | public | MUST | All fields from doc 06 §5.3 render. The sources list shows publisher, date and accessed date | 07 §12.6 · `case_studies`, `case_study_sources` · FE-04 |
| FR-C-04 | Facts and interpretation are visibly separated. "Lessons learned" sits under a heading marked as interpretation | public | MUST | Separate visual block with the label "Our interpretation" | FE-04 · 01 §6.2 |
| FR-C-05 | A case page shows a kind badge: "Documented case" (`INDIVIDUAL_CASE`) or "Documented pattern from research" (`RESEARCH_PATTERN`) | public | MUST | Badge present | FE-04 |
| FR-C-06 | Content warning interstitial: when `content_warning` is set, the body is collapsed until the visitor clicks "Continue" | public | MUST | Body hidden until clicked. The choice is remembered for the session only | FE-04 |
| FR-C-07 | **At least 3 pages published** at the hackathon, from the doc 01 §6.3 seed list | admin | MUST | 3 `PUBLISHED`, each `fact_check_status=VERIFIED` and ≥ 1 `FACTS` source | DB-07 |
| FR-C-08 | Publishing requires `fact_check_status=VERIFIED` and ≥ 1 `FACTS` source | system | MUST | The API returns 400 with a listing of missing fields otherwise | 07 §13 · BE-11 |
| FR-C-09 | Case studies never contain abusive images, intimate images or reproduced abusive text beyond a short paraphrase | admin | MUST | Editorial checklist in the CMS (checkbox required to publish) | FE-16 |

## D — Digital safety and protection (P-06)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-D-01 | Guide index lists the 10 guides (doc 06 §5.2 `guide_key`s); filter by platform | public | MUST | Unpublished ones are listed as "coming soon" | 07 §12.3 · FE-05 |
| FR-D-02 | Guides are step-by-step: numbered steps, platform-specific variants where relevant | public | MUST | Each guide has ≥ 3 steps. Platform tabs appear when steps carry `platform` | 07 §12.4 · FE-05 |
| FR-D-03 | **At least 3 guides** at the hackathon: `preserving_evidence`, `account_security`, `reporting_to_platforms` | admin | MUST | `PUBLISHED`, sourced | DB-07 |
| FR-D-04 | The evidence-preservation guide covers: full-screen screenshots that show the URL, date/time and account handle; copying links to content and profile; not engaging with the abuser; storing copies securely; and using the platform's report function after capturing | admin | MUST | Content check | DB-07 |
| FR-D-05 | Reporting-to-platform guides link only to official help-centre URLs (`platforms.reporting_url`), with a verification date | admin | MUST | URL is on the platform's own domain | `platforms` |
| FR-D-06 | Remaining 7 guides | admin | SHOULD | Published | — |
| FR-D-07 | Printable / offline-friendly view of a guide (print CSS) | public | SHOULD | Print preview shows the steps without navigation | FE-05 |

## E — Support and resource directory (P-08)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-E-01 | Searchable directory with full-text search over name, description and services | public | MUST | Searching "legal" returns EWLA (seed) | 07 §12.7 · `resources.search_tsv` · BE-03, FE-07 |
| FR-E-02 | Filters: resource type, service area, service, emergency only | public | MUST | Filters combine with AND | 07 §12.7 · FE-07 |
| FR-E-03 | Each entry shows: name, description, services, location/service area, official website, contact info (only if published by the organisation), source link and "last verified" date | public | MUST | All fields render. A missing value shows "Not published" | FE-07 |
| FR-E-04 | Entries with `last_verified_at` > 12 months are hidden from public endpoints | system | MUST | Test with a backdated row | BE-03 |
| FR-E-05 | Ethiopian resources rank first, then regional, then international | system | MUST | Ordering test | BE-03 |
| FR-E-06 | Seed data includes only verified entries (doc 01 §6.5). Anything marked *verify* is excluded | admin | MUST | Seed file reviewed. Each entry has `source_url` | DB-07 |
| FR-E-07 | "Suggest a correction" link (opens a mailto or form; no personal data required) | public | SHOULD | — | FE-07 |

## F — AI awareness assistant (P-07)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-F-01 | Conversational chat with streamed answers. History is held in the browser only (max 10 messages) | public | MUST | No message text is persisted server-side (verified by DB inspection and log grep in TST-04) | 07 §14.1 · AI-10, FE-06 |
| FR-F-02 | Answers use RAG over **published** topics, guides, resources and case studies only (top-k=6) | system | MUST | Every answer returns a `citations` event. Citations are retrieved slugs only | 07 §14.1 · `kb_chunks` · AI-09, AI-10 |
| FR-F-03 | The answer structure follows the brief: (1) what type of abuse this *might* be, (2) practical safety steps, (3) evidence preservation, (4) platform reporting options, (5) relevant pages, (6) support resources | system | MUST | The reference example from the brief (unwanted sexual messages on Instagram after blocking) yields all 6 elements in the evaluation (AI-10 test set) | AI-10 |
| FR-F-04 | **Emergency mode:** if a message indicates immediate danger, a threat to life, self-harm or a child at risk, the system returns a fixed pre-approved message plus `is_emergency` resources, and does **not** call the LLM | system | MUST | 20/20 emergency test prompts (English) trigger the mode. 0/20 benign prompts trigger it | 07 §14.1 · AI-10 |
| FR-F-05 | No victim blaming, no definitive legal conclusions, no legal advice. Hedged language ("this may be…") | system | MUST | The system prompt contains these rules. A red-team set of 15 prompts passes manual review | AI-10 · doc 08 |
| FR-F-06 | Does not ask for personal information. Phone numbers, emails and URLs typed by the user are redacted before the LLM call | system | MUST | Unit test on the redaction function. The LLM request log (dev only) shows the redaction | AI-10 |
| FR-F-07 | Links in the output are restricted to retrieved slugs and verified resource URLs. Other URLs are stripped | system | MUST | Post-check unit test | AI-10 |
| FR-F-08 | If the LLM is unavailable, the assistant returns the top retrieved passages with links and an apology | system | MUST | Simulated provider failure → `error` event with `fallback` | AI-10 |
| FR-F-09 | Starter questions (4–6) shown on an empty chat | public | MUST | 07 §14.2 | FE-06 |
| FR-F-10 | Permanent disclaimer: "General information, not legal advice. In danger? Call 991 (Police)." | public | MUST | Visible on P-07 and in the floating launcher | FE-06 |
| FR-F-11 | Floating launcher on all public pages except P-09 (to avoid distraction during reporting) | public | SHOULD | — | FE-06 |
| FR-F-12 | Amharic questions answered in Amharic | public | FUTURE | Only after the evaluation shows acceptable quality | AI-10 |

## G — Incident reporting (P-09, P-10, P-11)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-G-01 | Multi-step form: (1) What happened (platform, type if known, date, description) → (2) Links (content URL(s), profile URL) → (3) Files (screenshots) → (4) Contact (optional) → (5) Consent and review → submit | reporter | MUST | Each step validates before advancing. Back navigation preserves input. Nothing is stored server-side until submit (except uploads) | 07 §3.2 · FE-08 |
| FR-G-02 | Fields per the brief: platform, original content link, public profile link, description, incident date (with an "approximate" option), type of abuse ("Not sure" allowed), supporting files, optional contact details | reporter | MUST | Maps 1:1 to the 07 §3.2 body | `incidents`, `incident_links` · BE-05 |
| FR-G-03 | Anonymous submission is the default. No account, no email required | reporter | MUST | A submission with only a description and consent succeeds | BE-05 |
| FR-G-04 | File upload: ≤ 5 files, ≤ 10 MB each, JPEG/PNG/WebP/PDF, type checked by magic bytes. Progress and removal are supported | reporter | MUST | 07 §3.1 validation. A wrong type gives an inline error | BE-04, SEC-02, FE-08 |
| FR-G-05 | The backend validates the submission (schema, consent, honeypot, captcha, rate limit) | system | MUST | Each failure returns the correct 07 §0.1 code. No partial incident is created | BE-05, SEC-03 |
| FR-G-06 | Unique reference `TFG-YYYY-XXXXXX` and a tracking code generated. The tracking code is shown **once** with copy and download-as-text options and a warning to store it safely | system | MUST | The reference matches the regex. The tracking code is stored only as an Argon2id hash | `incidents.reference`, `tracking_code_hash` · BE-05, FE-09 |
| FR-G-07 | Sensitive fields (description, contact details, filenames) are encrypted at rest | system | MUST | A DB dump shows ciphertext only | SEC-01 |
| FR-G-08 | Authorised reviewers are notified with an in-app notification that contains no incident content | system | MUST | `notifications` row with `kind=NEW_INCIDENT` and IDs only | BE-05 · D-09 |
| FR-G-09 | The submission enters the review queue (`status=RECEIVED`) and supported links are auto-collected | system | MUST | `collect_url` jobs queued for YouTube links | BE-05, OS-02 |
| FR-G-10 | Confirmation page (P-10): reference, tracking code, what happens next, evidence-preservation tips, support resources | reporter | MUST | Content present. No incident details echoed | FE-09 |
| FR-G-11 | "I am in immediate danger" checkbox → emergency guidance on the confirmation page and incident `priority=1`, `danger_flag=true` | reporter | MUST | Test | BE-05, FE-08 |
| FR-G-12 | Tracking (P-11): reference + tracking code → status (4 values), submission date, last-updated date, generic message. No details, links or files | reporter | MUST | 07 §3.3. Wrong code → generic error. Rate-limited | BE-05, FE-09 |
| FR-G-13 | The reporter replies to an information request via the tracking page (text + up to 3 files) | reporter | SHOULD | 07 §3.4. The incident returns to `IN_REVIEW` | BE-05, FE-09 |
| FR-G-14 | Self-service deletion request via the tracking page (contact details only, or the entire submission) | reporter | SHOULD | 07 §3.5 creates `deletion_requests`. Processing is FR-U-09 | BE-05, SEC-06 |
| FR-G-15 | Privacy notice (P-12) versioned. The version accepted is stored with the incident | reporter | MUST | `consent_version` and `consent_given_at` stored | SEC-07, FE-08 |
| FR-G-16 | Reports are never publicly displayed. No public endpoint returns incident data beyond FR-G-12 | system | MUST | Authz matrix test | TST-04 |
| FR-G-17 | Form copy is trauma-informed: non-blaming, explains why each field is asked, all fields except consent are optional | reporter | MUST | Content review against doc 11 copy guidelines | FE-08 |

## H — OSINT data collection (P-R08)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-H-01 | **Collect by URL** for YouTube comment, reply and video URLs via the official YouTube Data API v3 | investigator, system | MUST | A comment URL (`watch?v=…&lc=…`) creates a content item with all available fields within 30 s | 07 §5.1 · `collection_jobs` · OS-01, OS-02 |
| FR-H-02 | **Scoped scan** of the comments of one YouTube video (paginated `commentThreads.list`, optional replies), bounded by `max_comments` (default 2,000, cap 10,000) | investigator | MUST | Progress (`items_collected`) visible. `api_units_used` recorded. The job ends `SUCCEEDED`, `PARTIAL` or `FAILED` with `error_code` (e.g. `COMMENTS_DISABLED`) | 07 §5.1 · OS-03 |
| FR-H-03 | **Manual capture** for any platform: URL, exact transcription, author fields as displayed, displayed time, capture time and ≥ 1 screenshot. Labelled "Manual capture — not API-verified" | investigator | MUST | 07 §5.5. The evidence record is created as `PENDING_REVIEW` | OS-04 |
| FR-H-04 | **Demo mode:** load documented synthetic fixtures with `source_mode=DEMO`. A red banner appears on every page showing demo items. Never presented as live collection | investigator | MUST | 07 §5.1 `DEMO_LOAD`. Disabled when `demo_mode_visible=false` | OS-06 |
| FR-H-05 | URL resolver: detects the platform and IDs from a URL without fetching. Unsupported platforms suggest manual capture | investigator | MUST | 07 §5.7. Tested with 20 URL forms (youtu.be, shorts, `lc=`, mobile `m.`) | OS-01 |
| FR-H-06 | Quota and budget display: YouTube units used today vs budget; X spend vs budget | investigator | MUST | 07 §5.6 | BE-07, FE-14 |
| FR-H-07 | Jobs exceeding budget are refused with `QUOTA_EXCEEDED` before calling the API | system | MUST | Test with a budget of 0 | OS-02 |
| FR-H-08 | **X connector**: collect a single post and its author by URL (pay-per-use), behind `x_connector_enabled` and `x_monthly_budget_usd` | investigator | SHOULD | Disabled by default. The estimated cost is shown before running | OS-05 · D-06 |
| FR-H-09 | Cancel a queued or running job | investigator | MUST | 07 §5.4. The job ends `CANCELLED`; items already collected are kept | BE-07 |
| FR-H-10 | No collection by keyword, hashtag or user-timeline monitoring; no `search.list` | system | MUST | No such endpoint exists (inspection) | 12 §3 |
| FR-H-11 | Collection never uses logged-in sessions, fake accounts or headless browsing of platform pages | system | MUST | Code inspection: connectors use only official APIs | 12 §3 |
| FR-H-12 | Telegram public-channel connector | investigator | FUTURE | Pending legal review | 09 |
| FR-H-13 | Meta Content Library (research only, via the partner institution) | — | FUTURE | Cannot be used for evidence | D-10 |

## I — Content extraction

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-I-01 | Extract and store: platform, username, public account ID, profile URL, post URL, comment URL (if applicable), content text, publication timestamp, collection timestamp, available public metadata | system | MUST | For a YouTube comment, all fields are populated from SI-01 fields (02 §3.3) | `content_items`, `public_accounts`, `content_snapshots` · OS-02 |
| FR-I-02 | Unavailable fields are stored as `null` and listed in `missing_fields`. The UI shows "Not available from source". **Never inferred or fabricated** | system | MUST | Manual capture without `published_at` → null, with the displayed text "3 days ago" kept separately | 07 §6.1 · OS-04 |
| FR-I-03 | The text is stored exactly as received (no normalisation) in the snapshot. Any normalised copy used for AI is computed on the fly | system | MUST | Byte-equal to the API `textOriginal` | EV-01 |
| FR-I-04 | The raw API response is stored as canonical JSON in object storage (`raw` bucket) and hashed | system | MUST | `raw_file_id` set; the hash matches | EV-01, EV-02 |
| FR-I-05 | Parent context captured: for a reply, the parent comment; for a comment, the video ID, title and channel | system | MUST | `parent_content_id` / `parent_url` set | OS-02 |
| FR-I-06 | Language detection per item (`amh`, `eng`, `orm`, `tir`, `und`) | system | MUST | Ethiopic-script text → `amh` or `tir` (script detection); `und` when uncertain | AI-02 |
| FR-I-07 | De-duplication: re-collecting the same platform content ID creates a new snapshot, not a new item | system | MUST | UNIQUE constraint; the chain is extended | DB-03, EV-02 |
| FR-I-08 | OCR of uploaded screenshots to pre-fill transcription | investigator | FUTURE | — | — |

## J — AI-powered harassment detection

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-J-01 | Classify each collected item into one of the 7 categories (README §3.5) with category scores | system | MUST | `classifications` row per snapshot | 07 §7 · AI-03, AI-04, AI-06, AI-08 |
| FR-J-02 | Return for every prediction: predicted category, confidence (model score), textual indicators (character spans + reason), short explanation (≤ 600 chars), limitations, review status | system | MUST | All fields non-null (indicators may be an empty list for `NON_ABUSIVE`) | 07 §7 · AI-06 |
| FR-J-03 | Context flags distinguish direct harassment from quoted abuse, victim testimony, educational discussion, satire, legitimate criticism and non-abusive disagreement | system | MUST | On the contrast set (AI-01), items flagged `VICTIM_TESTIMONY` / `EDUCATIONAL_DISCUSSION` / `QUOTED_ABUSE` are classified `NON_ABUSIVE` (or not auto-promoted to evidence) at ≥ the rate reported in the evaluation | AI-01, AI-04, AI-07 |
| FR-J-04 | Two-model design: a local encoder baseline (`cardiffnlp/twitter-roberta-base-hate-latest`) plus an LLM contextual classifier. Their agreement is shown | system | MUST | `models.agree` returned. Disagreement adds the limitation `MODELS_DISAGREE` | AI-03, AI-04, AI-06 |
| FR-J-05 | Encoder-only mode when the LLM is disabled (`llm_enabled_restricted=false`) or unavailable: `is_partial=true` and a limitation note | system | MUST | Works with no LLM key configured | AI-06 · D-05 |
| FR-J-06 | Items with `predicted_category ≠ NON_ABUSIVE` and `confidence ≥ abuse_threshold` automatically create an evidence record `NEWLY_DETECTED` | system | MUST | Threshold read from `system_settings` | EV-03 |
| FR-J-07 | Language limitations: items in languages without published evaluation metrics get limitation `LANGUAGE_NOT_EVALUATED:{code}`. Amharic is labelled "experimental" until AI-07 reports metrics | system | MUST | Label shown in the AI panel | AI-07 |
| FR-J-08 | Every AI display carries the fixed label "AI detection — requires human review. Not a finding of wrongdoing." | system | MUST | Present in the API (`label`) and rendered (FE test) | 07 §7 · FE-13 |
| FR-J-09 | Re-classification creates a new run and row. Old results are kept | investigator | MUST | 07 §7.1 | AI-08 |
| FR-J-10 | Model info page: active models and revisions, prompt version, taxonomy version, evaluated languages, latest metrics | investigator | MUST | 07 §7.4 | BE-08 |
| FR-J-11 | Preview classification of ad-hoc text without storing it | investigator | SHOULD | 07 §7.5 | BE-08 |
| FR-J-12 | Evaluation reported for false positives, false negatives and bias (per language, per context flag), with results published to the model-info page | system / team | MUST | AI-07 report exists before the demo | AI-07 |
| FR-J-13 | Amharic fine-tuned encoder (`Davlan/afro-xlmr-large-76L` on AfriHate + UHH Amharic) | team | SHOULD | Used only if it beats the LLM-only path on the Amharic test set | AI-05 |
| FR-J-14 | Reviewer decisions feed an error-analysis export (agree/disagree with AI, by category) | system | SHOULD | CSV export, admin only, no content text | AI-07 |

## K — Public account identification (P-R07 panel, P-R16)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-K-01 | For each content item, show the account panel: platform, username, platform account ID, profile URL, original post/comment URL, associated content, publication timestamp | investigator | MUST | All fields from `public_accounts` + `content_items`. Nulls shown as "Not available from source" | 07 §6.4 · FE-13 |
| FR-K-02 | Account data comes only from what the platform API returns (or manual entry, labelled as such). The allowed `public_metadata` fields are whitelisted (doc 09 §6) | system | MUST | Unit test: non-whitelisted fields are dropped | OS-02 |
| FR-K-03 | A persistent disclaimer: "This identifies a platform account, not a person." | investigator | MUST | Present in the API and the UI | 07 §6.4 |
| FR-K-04 | List other collected content from the same account **on the same platform** | investigator | MUST | 07 §6.5. No cross-platform linking | BE-07 |
| FR-K-05 | Exact-match account lookup only (platform + username); no fuzzy people search | investigator | MUST | 07 §6.6 | BE-07 |
| FR-K-06 | Every account view is audited (`account.view`) | system | MUST | Audit row present | SEC-04 |
| FR-K-07 | No deanonymisation features: no cross-platform matching, location inference, face matching, or real-name fields | system | MUST | Schema inspection: `public_accounts` has no such fields | 12 §3 |
| FR-K-08 | Account info never appears on any public route or public API | system | MUST | Authz matrix test | TST-04 |

## L — Evidence collection and preservation

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-L-01 | An evidence record holds: incident reference, platform, account identifier, original content, source URL, publication timestamp, collection timestamp, screenshot(s), SHA-256 hashes, AI classification, model confidence, reviewer decision, review notes | system | MUST | 07 §8.3 response contains all of these | `evidence_records` and related · EV-02, BE-09 |
| FR-L-02 | Original material (snapshots, files) is immutable and stored separately from AI output (`classifications`) and human judgement (`reviews`, `investigation_notes`) | system | MUST | DB triggers reject UPDATE/DELETE on snapshots and history (test) | DB-04 · EV-02 |
| FR-L-03 | SHA-256 computed server-side for every file and canonical capture record. A manifest hash per evidence record | system | MUST | Recomputing gives an identical value | EV-01, EV-02 |
| FR-L-04 | Who/what collected each item, and when, is recorded (`captured_by_actor`, `captured_by_user_id`, `connector`, `captured_at`) | system | MUST | Fields non-null | DB-03 |
| FR-L-05 | Investigators attach their own screenshots (`INVESTIGATOR_CAPTURE`) to evidence | investigator | MUST | 07 §8.7. The file is scanned before it counts in the manifest | EV-02, SEC-02 |
| FR-L-06 | Integrity verification on demand recomputes all hashes and the snapshot chain and returns PASS/FAIL per item, with the disclaimer that a hash does not prove authenticity or admissibility | investigator | MUST | 07 §8.9. A tampered object in MinIO → FAIL + admin notification | EV-05 |
| FR-L-07 | The 30-day YouTube refresh: re-fetch before 30 days; purge text and raw JSON when the source is gone or the policy requires it; keep hashes; status `SOURCE_UNAVAILABLE` | system | MUST | Simulated time test | OS-07 · D-04 |
| FR-L-08 | Purged items show "Content purged under policy X on date Y" and verify as `PURGED` (not FAIL) | system | MUST | 07 §8.9 | EV-05 |
| FR-L-09 | Manual creation of evidence from any content item, with a reason | investigator | MUST | 07 §8.2. Duplicate → 409 | BE-09 |
| FR-L-10 | External archive (Wayback SPN2) as an admin-only, audited action with a warning about republishing abuse | admin | SHOULD | 07 §8.10 | EV-06 |
| FR-L-11 | WORM object lock on the evidence and reports buckets | system | FUTURE (production) | — | DEP · doc 10 |
| FR-L-12 | RFC 3161 trusted timestamping of manifests | system | FUTURE | — | doc 10 |

## M — Human verification (P-R06, P-R07)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-M-01 | Review queue with filters (status, platform, category, date, confidence, agreement, claimed by, source mode) and sort | investigator | MUST | 07 §8.1 | FE-12, BE-09 |
| FR-M-02 | The evidence detail shows three visually separated sections: **Original material**, **AI interpretation**, **Human review**. Allegations from the reporter are shown in a fourth labelled block | investigator | MUST | Section headings and colour coding per doc 11 | FE-13 |
| FR-M-03 | Claim/release: a claimed record is `UNDER_REVIEW` and locked to that reviewer for 4 h of inactivity | investigator | MUST | 07 §8.5/§8.6. Concurrent claim → 409 | EV-04 |
| FR-M-04 | Record a decision: `RELEVANT_EVIDENCE`, `REJECTED`, `INCOMPLETE` or `SOURCE_UNAVAILABLE`, with a mandatory rationale (≥ 20 chars), reviewer category, agreement with AI, observed source state and an attestation checkbox | investigator | MUST | 07 §9.1 validation rules | EV-04, BE-09 |
| FR-M-05 | `RELEVANT_EVIDENCE` requires a linked incident and either a logged source check or (source removed/private + an attached screenshot) | system | MUST | API rejects otherwise | EV-04 |
| FR-M-06 | "Open original source" button logs a source check, then opens the URL in a new tab with `rel="noopener noreferrer"` | investigator | MUST | 07 §6.3; audit row | FE-13 |
| FR-M-07 | Notes with an assertion type (`ALLEGATION`, `AI_DETECTION`, `HUMAN_OBSERVATION`, `ESTABLISHED_FACT`). `ESTABLISHED_FACT` requires a basis. Notes are append-only (`supersedes_note_id`) | investigator | MUST | 07 §9.4/§9.5 | BE-09, FE-13 |
| FR-M-08 | Request additional information: creates `info_requests`, sets the incident to `AWAITING_INFORMATION` and the evidence to `INCOMPLETE` where applicable. The message to the reporter is checked for leaks (no URLs, handles or emails) | investigator | MUST | 07 §4.6 | BE-06 |
| FR-M-09 | Full status history visible | investigator | MUST | 07 §9.3 | FE-13 |
| FR-M-10 | Second-opinion review: a second reviewer may add a review. The latest decision wins, but all are shown | investigator | SHOULD | Multiple `reviews` rows | EV-04 |
| FR-M-11 | Bulk promote `NEWLY_DETECTED` → `PENDING_REVIEW` | investigator | MUST | 07 §8.12 | BE-09 |
| FR-M-12 | AI never sets `RELEVANT_EVIDENCE` or `REJECTED`. Only a human review does | system | MUST | Code path test: the only writer of those statuses is `review_service` | EV-04 |

## N — Evidence report generation (P-R09)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-N-01 | Generate a PDF report for an incident and selected reviewed evidence records (asynchronously), with options from 07 §10.1 | investigator | MUST | 07 §10.1. Status polled until `SUCCEEDED` | EV-07, BE-09 |
| FR-N-02 | The report contains: incident identification, source information, public account information, original content, timestamps (published, collected, reviewed), evidence files (embedded screenshots), integrity hashes, AI analysis (labelled), human review notes (by assertion type), verification status, and an integrity appendix | system | MUST | Golden-file test of the section headings | EV-07 · doc 10 §8 |
| FR-N-03 | The report states on page 1 and in each AI section: AI classifications are not legal conclusions | system | MUST | Text present | EV-07 |
| FR-N-04 | Report ID `RPT-…` and page numbering in the footer. The PDF SHA-256 is stored and shown in the UI | system | MUST | `reports.pdf_sha256` | EV-07 |
| FR-N-05 | Amharic text renders correctly (Noto Sans Ethiopic embedded) | system | MUST | A PDF with Amharic content has no missing-glyph boxes (visual check + font list from `pdffonts`) | EV-07 |
| FR-N-06 | Reporter contact details are redacted by default | system | MUST | Option `redact_reporter_contact=true` by default | EV-07 |
| FR-N-07 | Demo reports are watermarked "DEMONSTRATION" on every page | system | MUST | Visual check | EV-07 |
| FR-N-08 | Report verification: upload a PDF or a hash → match / no match | investigator | SHOULD | 07 §10.5 | EV-08 |
| FR-N-09 | Downloads are via presigned URLs (60 s) and audited | system | MUST | 07 §10.4 | BE-09 |

## P — Investigation dashboard (P-R03, P-R04, P-R05)

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-P-01 | Overview counters: total incidents, content items collected, abuse detections, pending reviews, completed reviews, by-category breakdown, recent activity | investigator | MUST | 07 §11.1/§11.2. Counts match DB queries in the test | BE-10, FE-10 |
| FR-P-02 | Platform breakdown and AI–human agreement rate | investigator | MUST | 07 §11.1 | FE-10 |
| FR-P-03 | Time-series chart (incidents/detections per week) | investigator | SHOULD | 07 §11.3 | FE-10 |
| FR-P-04 | Incident list with search (by reference) and filters (platform, abuse category, date, status, assignee) | investigator | MUST | 07 §4.1 | FE-11 |
| FR-P-05 | Incident detail: decrypted description, links with collection status, files (sanitised preview), evidence list, notes, info requests, status controls | investigator | MUST | 07 §4.3/§4.4 | FE-11 |
| FR-P-06 | No public accusation view or offender leaderboard. There is no "top accounts" widget even in the restricted app | system | MUST | Inspection | 12 §3 |
| FR-P-07 | The demo-data toggle (`include_demo`) is visible when demo mode is on | investigator | MUST | — | FE-10 |
| FR-P-08 | Notifications bell (unread count, list, mark read) | investigator | MUST | 07 §15.9 | FE-10 |

## U — User, role and system administration

| ID | Requirement | Actor | Pri | Acceptance criteria | Trace |
|----|-------------|-------|-----|---------------------|-------|
| FR-U-01 | Login with email + password; generic error messages; lockout after 5 failures for 15 min | investigator, admin | MUST | 07 §1.1 | AU-01, AU-05 |
| FR-U-02 | Mandatory TOTP MFA for every restricted user (enrol on first login; 8 recovery codes) | investigator, admin | MUST | No restricted endpoint is reachable with a partial session (test) | AU-03 |
| FR-U-03 | Invite-only accounts: an admin invites, the invite link is valid for 72 h, and the user sets a password and accepts the code of conduct | admin | MUST | 07 §2.2, §1.8 | AU-01, BE-12 |
| FR-U-04 | RBAC with the permission matrix of doc 06 §3.5. The `investigator` and `admin` roles are seeded | admin | MUST | Authz matrix test over all endpoints | AU-04, DB-02, TST-04 |
| FR-U-05 | User management: list, view, edit, deactivate (revokes sessions), assign roles, reset MFA (with reason). Removing the last admin is not allowed | admin | MUST | 07 §2 | BE-12, FE-15 |
| FR-U-06 | Custom roles with permission selection | admin | SHOULD | 07 §2.9/§2.10 | BE-12, FE-15 |
| FR-U-07 | Audit log viewer with filters and hash-chain verification | admin | MUST | 07 §15.1/§15.2 | SEC-04, FE-15 |
| FR-U-08 | Settings (feature flags, budgets, thresholds) editable with validation; every change audited | admin | MUST | 07 §15.3 | BE-12, FE-15 |
| FR-U-09 | Deletion requests: list, approve/refuse with a reason, legal hold. Approved requests run a purge job | admin | MUST (admin processing); self-service intake SHOULD (FR-G-14) | 07 §15.4–§15.6 | SEC-06, FE-15 |
| FR-U-10 | Job monitor: list jobs, see errors, retry failed jobs | admin | MUST | 07 §15.7 | BE-12, FE-15 |
| FR-U-11 | CMS: create, edit, publish and archive topics, guides, case studies and resources, with publish validation | admin | MUST: API + seed import; SHOULD: full WYSIWYG editor | 07 §13 | BE-11, FE-16 |
| FR-U-12 | Knowledge-base reindex after content changes (automatic on publish, manual trigger available) | admin | MUST | 07 §15.8 | AI-09 |
| FR-U-13 | Sessions: idle timeout 30 min, absolute 12 h, logout everywhere | investigator, admin | MUST | 06 §3.6 | AU-02 |
| FR-U-14 | Multi-organisation tenancy (partner orgs see only their own incidents) | admin | FUTURE | — | — |

---

## Traceability matrix (module → requirements → API → tables → pages → tasks)

| Module | MUST requirements | SHOULD / FUTURE | API (07) | Tables (06) | Pages | Tasks |
|--------|-------------------|-----------------|----------|-------------|-------|-------|
| E2E | FR-E2E-01 | — | §3, §5–§10 | all investigation tables | P-R06…P-R09 | TST-03 |
| A | A-01…A-08 | A-09 | §12.9 | system_settings, case_studies, resources | P-01 | FE-02, FE-17, DB-07 |
| B | B-01…B-03, B-05…B-07 | B-04, B-08 | §12.1–12.2, §13 | education_topics | P-02, P-03 | FE-03, BE-03, BE-11, DB-07 |
| C | C-01, C-03…C-09 | C-02 | §12.5–12.6, §13 | case_studies, case_study_sources | P-04, P-05 | FE-04, BE-11, DB-07 |
| D | D-01…D-05 | D-06, D-07 | §12.3–12.4 | safety_guides, platforms | P-06 | FE-05, DB-07 |
| E | E-01…E-06 | E-07 | §12.7–12.8 | resources | P-08 | FE-07, BE-03 |
| F | F-01…F-10 | F-11, F-12 | §14 | kb_chunks | P-07 | AI-09, AI-10, FE-06 |
| G | G-01…G-12, G-15…G-17 | G-13, G-14 | §3 | incidents, incident_links, incident_files, stored_files, info_requests, deletion_requests, notifications | P-09…P-12 | BE-04, BE-05, FE-08, FE-09, SEC-01…SEC-03 |
| H | H-01…H-07, H-09…H-11 | H-08, H-12, H-13 | §5 | collection_jobs, jobs | P-R08 | OS-01…OS-06, BE-02, BE-07 |
| I | I-01…I-07 | I-08 | §6.1–6.2 | content_items, content_snapshots, stored_files | P-R07 | OS-02, OS-04, EV-01, AI-02 |
| J | J-01…J-10, J-12 | J-11, J-13, J-14 | §7 | classification_runs, classifications | P-R07 | AI-01…AI-08, BE-08 |
| K | K-01…K-08 | — | §6.4–6.6 | public_accounts | P-R07, P-R16 | OS-02, BE-07, FE-13 |
| L | L-01…L-09 | L-10, L-11, L-12 | §8 | evidence_records, evidence_files, content_snapshots | P-R07 | EV-01…EV-05, OS-07, DB-04 |
| M | M-01…M-09, M-11, M-12 | M-10 | §8.1, §8.5–8.6, §9, §4.6 | reviews, evidence_status_history, investigation_notes, info_requests | P-R06, P-R07 | EV-04, BE-09, FE-12, FE-13 |
| N | N-01…N-07, N-09 | N-08 | §10 | reports, report_items, stored_files | P-R09 | EV-07, EV-08, FE-14 |
| P | P-01, P-02, P-04…P-08 | P-03 | §4, §11, §15.9 | (read) notifications | P-R03…P-R05 | BE-10, BE-06, FE-10, FE-11 |
| U | U-01…U-05, U-07…U-13 | U-06, U-14 | §1, §2, §13, §15 | users, roles, permissions, role_permissions, user_roles, user_sessions, audit_logs, system_settings, deletion_requests, jobs | P-R01, P-R02, P-R10…P-R15 | AU-01…AU-05, BE-11, BE-12, SEC-04, SEC-06, FE-15, FE-16 |


---

## Module V — Continuous Screen Recording & Automated Evidence Capture (Updated Baseline)

Live Screen Recording is the **primary manual evidence-capture workflow** for conversations and web/desktop content that the user is authorized to access. Manual screenshot/file uploads remain supported as a fallback.

| ID | Requirement | Description | Priority |
|---|---|---|---|
| FR-REC-01 | Explicit user-initiated capture | Recording starts only after explicit user action, authorization confirmation, and native browser `navigator.mediaDevices.getDisplayMedia()` permission. No covert or automatic background recording. | MUST |
| FR-REC-02 | Continuous recording controls | Dedicated Live Capture UI supporting `READY`, `REQUESTING_PERMISSION`, `RECORDING`, `PAUSED`, `UPLOADING`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED` states, persistent recording indicator, pause/resume/stop, duration, source type, and moment bookmarking. | MUST |
| FR-REC-03 | Stream end & permission revocation | Detect browser `ended` events on `MediaStreamTrack` when the user revokes sharing or closes the shared window, and safely transition session state. | MUST |
| FR-REC-04 | Chunked upload & finalization | Periodic chunk upload during active session with sequence ordering, idempotent duplicate prevention, retry on network interruption, and server-side SHA-256 hashing upon finalization. | MUST |
| FR-REC-05 | Immutable original recording | Original recording stored in private `recordings` object storage bucket; never overwritten by OCR, compression, or redaction. | MUST |
| FR-REC-06 | Automated frame extraction | Configurable periodic keyframe extraction and scene-change detection; deduplicates near-identical frames while preserving frame timestamps, sequence numbers, and per-frame SHA-256 hashes. | MUST |
| FR-REC-07 | OCR & transcript construction | Multilingual OCR (English + Amharic where supported; tested limitations documented) extracting visible text, sender names, timestamps, and confidence scores; builds ordered, deduplicated transcript linked to source frames without inventing missing text. | MUST |
| FR-REC-08 | Human review & AI integration | Investigators can play back the original recording, jump to bookmarked/extracted frames, edit a separate human-reviewed text layer without altering raw OCR, and submit selected transcript content to the AI classification pipeline with the mandatory human-review disclaimer. | MUST |
| FR-REC-09 | Manual upload fallback | Existing manual screenshot and file upload endpoints and UI remain fully functional as fallback when Screen Capture API is unsupported (e.g. mobile browsers) or unavailable. | MUST |
