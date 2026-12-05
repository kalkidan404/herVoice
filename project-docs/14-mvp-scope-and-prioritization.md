# Document 14 — MVP Scope and Prioritization

> Related: [README (task list §3.8b, decisions §4)](README.md) · [01 PRD](01-product-requirements-document.md) · [03 Functional requirements](03-functional-requirements.md) · [07 API](07-api-specification.md) · [09 OSINT](09-osint-collection-strategy.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [13 Tasks](13-development-task-breakdown.md) · [16 Testing & deployment](16-testing-and-deployment-plan.md) · [17 Roadmap](17-project-roadmap.md)

## 0. Planning assumptions

The hackathon length was not given, so these assumptions are explicit. If they are wrong, re-plan using the scope-cut ladder (§8).

| Assumption | Value |
|------------|-------|
| Build window | **72 hours**, with a **48-hour compression variant** (§8, doc 17 §3) |
| Team | 4–5 people: 1 backend/security lead, 1 frontend lead, 1 AI/ML, 1 OSINT/evidence + DevOps, and optionally 1 content/research + design + pitch |
| Coding agent | Google Antigravity is the main code producer. Humans write the prompts, review every output, and own the tests and the demo |
| Pre-work | Phase 0 (doc 17 §2) is done **before** the clock starts: API keys, team-controlled YouTube test video, verified content and sources, datasets downloaded |
| Real data | **None.** The MVP processes only team-generated content and labelled demo fixtures. Real survivor data waits until decisions D-02/D-03 are resolved (README §4) |

## 1. Prioritization rules

1. **MUST** = needed to demonstrate the 7-step investigation workflow (§3) end to end, or needed to make the public site credible and safe. Without it, the product either doesn't work or is irresponsible to show.
2. **SHOULD** = adds clear value, but the demo still works without it. It is built only after every MUST task passes its acceptance criteria.
3. **FUTURE** = needs partnerships, legal decisions, more data, or engineering beyond a hackathon.
4. A safety or privacy control attached to a MUST feature is itself a MUST. Examples: the AI disclaimer label, RBAC, MFA, file validation, the demo banner.

### Task-level split (consistent with doc 13)

| Priority | Tasks |
|----------|-------|
| **SHOULD** | AI-05 (Amharic fine-tune), OS-05 (X connector), EV-06 (external archive), FE-16 (CMS editor UI), BE-11 (CMS admin API). Public content is instead **seeded through DB-07** |
| **MUST** | Every other task in README §3.8b |

## 2. Feature prioritization by module

### Module A — Home page (P-01)

| Feature | Priority | Justification |
|---------|----------|---------------|
| TFGBV explanation, how-it-works, report CTA, support links | MUST | First impression; sets the non-surveillance tone |
| Statistics with visible sources (from `home_stats` setting, each with `source_url`) | MUST | Credibility; the brief forbids unsourced statistics |
| 3 featured case studies | MUST | Links to Module C |
| Animated / interactive data visualisations | FUTURE | Cosmetic |

### Module B — Awareness & education (P-02, P-03)

| Feature | Priority | Justification |
|---------|----------|---------------|
| 10 topic pages, all 9 sections each, English, seeded via DB-07 | MUST | A core public-value pillar, and the assistant's knowledge base |
| Content warnings, sources, `last_reviewed_at` | MUST | Ethical requirement |
| Amharic versions of the topic pages | SHOULD | Only if a native-speaker reviewer is available (D-07) |
| Afaan Oromo / Tigrinya versions | FUTURE | Needs translators and reviewers |

### Module C — Real Stories, Real Impact (P-04, P-05)

| Feature | Priority | Justification |
|---------|----------|---------------|
| 4–6 case pages built **only** from published, sourced material, `fact_check_status=VERIFIED` | MUST | A key differentiator. Research-pattern cases (e.g. CIR 2024/2025 findings) are acceptable as `RESEARCH_PATTERN` |
| Separation of documented facts from interpretation (`lessons_md` labelled) | MUST | Brief requirement |
| Admin-managed case library UI | SHOULD (FE-16/BE-11) | Seeding covers the demo |
| Survivor-contributed stories | FUTURE | Needs a consent process and a partner organisation (D-02) |

### Module D — Digital safety guides (P-06)

| Feature | Priority | Justification |
|---------|----------|---------------|
| 10 guides with concrete steps (seeded) | MUST | Practical value; RAG content |
| Per-platform tabs (Facebook, TikTok, Telegram, YouTube, X, Instagram) | SHOULD | Settings menus change often; needs ongoing verification |

### Module E — Support & resource directory (P-08)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Searchable directory with type and area filters; only entries verified within 12 months | MUST | Brief requirement. Seeded with organisations verified in Phase 0 (e.g. EWLA via its official site and the UK FCDO page; police 991) |
| Emergency resources pinned | MUST | Used by the assistant's emergency mode and the report form |
| Map view | FUTURE | Low value; risks exposing shelter locations |

### Module F — AI awareness assistant (P-07)

| Feature | Priority | Justification |
|---------|----------|---------------|
| RAG over published content, citations, suggested pages and resources | MUST | A strong demo moment that is low-risk (no personal data stored) |
| Safety filter → fixed emergency card (no LLM call) | MUST | Safety-critical |
| PII redaction before the LLM call; no conversation storage | MUST | Privacy |
| Amharic answers | SHOULD | Only if the evaluation shows acceptable quality (doc 08) |
| Voice input | FUTURE | |

### Module G — Incident reporting (P-09, P-10, P-11, P-12)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Multi-step anonymous form, uploads, consent, reference + tracking code | MUST | Workflow entry point |
| Malware scan, magic-byte validation, EXIF-stripped derivative | MUST | Security |
| Status tracking (coarse statuses only) | MUST | Brief requirement |
| Reply to info request via the tracking page | SHOULD | The endpoint exists (BE-05); the UI can be minimal |
| Deletion request via the tracking page | MUST | Privacy right; small effort |
| Email confirmation to reporter | FUTURE | Email leaks the existence of a report (D-09) |

### Module H — OSINT collection (P-R08)

| Feature | Priority | Justification |
|---------|----------|---------------|
| YouTube URL collection (comment, video, channel) | MUST | Real, free, lawful live collection (doc 09) |
| Scoped scan of one YouTube video's comments (max 2,000) | MUST | Shows AI-assisted detection, not just a lookup |
| Manual capture for non-API platforms | MUST | Facebook and Telegram dominate in Ethiopia; there is no API path |
| Demo connector + fixtures | MUST | Fallback if live collection fails |
| 30-day refresh job (OS-07) | MUST | YouTube policy compliance (D-04) |
| X connector (pay-per-use) | SHOULD | Depends on budget D-06 |
| Telegram public-channel connector | FUTURE | Needs a ToS and legal review |
| Meta Content Library, TikTok Research API | FUTURE | Institution eligibility (D-10); Ethiopia is not an eligible TikTok region |
| Keyword-wide platform monitoring | **CUT** | Not lawful or feasible (§7) |

### Module I — Content extraction

| Feature | Priority | Justification |
|---------|----------|---------------|
| Extract all fields in doc 06 `content_items`/`public_accounts`; nulls + `missing_fields` | MUST | Brief requirement |
| OCR of uploaded screenshots | FUTURE | Accuracy for Amharic script is unverified |

### Module J — AI harassment detection

| Feature | Priority | Justification |
|---------|----------|---------------|
| Encoder baseline (English) + LLM contextual classifier, fused output with category, score, indicators, explanation, limitations | MUST | Core innovation (doc 08) |
| Context flags (quoted, testimony, educational, satire…) | MUST | The brief requires context awareness |
| Evaluation harness + contrast set + published metrics page | MUST | No claim without measurement |
| Amharic fine-tuned encoder (AI-05) | SHOULD | Time-boxed experiment; LLM-only path for Amharic otherwise, labelled `AMHARIC_PERFORMANCE_LIMITED` |
| Active learning from reviewer decisions | FUTURE | Needs volume and governance |

### Module K — Public account identification (P-R07, P-R16)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Account panel: platform, username, account ID, profile URL, linked content, "account ≠ person" disclaimer | MUST | Brief says essential |
| Other collected content by the same account (within our data) | MUST | Needed for the targeted-harassment pattern |
| Cross-platform account linking | **CUT** | Deanonymisation risk (doc 12) |

### Module L — Evidence preservation

| Feature | Priority | Justification |
|---------|----------|---------------|
| Immutable snapshots, SHA-256, chain hash, manifest, evidence files | MUST | Core |
| Integrity verification endpoint + UI | MUST | Brief requirement |
| Investigator screenshot upload | MUST | The durable record under D-04 |
| External archive (Wayback) — admin only | SHOULD | Re-publication risk; off by default |
| RFC 3161 trusted timestamps | FUTURE | Adds independent time proof |
| WORM object lock | FUTURE (production) | MinIO in the demo |

### Module M — Human verification (P-R06, P-R07)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Queue, claim/release, source check, decision with rationale + attestation, notes with assertion types, request-info | MUST | The brief forbids AI-only verdicts |
| Second-reviewer (four-eyes) requirement | FUTURE | Needs more staff |

### Module N — Evidence reports (P-R09)

| Feature | Priority | Justification |
|---------|----------|---------------|
| PDF with all brief sections, hashes, disclaimers, demo watermark, Ethiopic font | MUST | Final workflow step |
| Report verification (upload PDF → match) | MUST | Small effort; strengthens the integrity story |
| Amharic report template | SHOULD | |

### Module P — Investigation dashboard (P-R03, P-R04, P-R05)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Summary counts, by category, by platform, recent activity | MUST | Brief requirement |
| Filters: platform, category, date, status | MUST | Brief requirement |
| Time-series charts | SHOULD | `GET /dashboard/timeseries` is cheap; the chart is optional |

### Module U — Users, roles, administration (P-R10 … P-R15)

| Feature | Priority | Justification |
|---------|----------|---------------|
| Invite user, assign roles, deactivate, revoke sessions, MFA reset | MUST | RBAC must be demonstrable |
| Audit log view + chain verification | MUST | Accountability |
| Settings (feature flags) + job monitor + quota | MUST | Needed to operate the demo |
| Deletion request processing | MUST | Privacy |
| Custom role editor UI | SHOULD | The API exists (BE-12); UI optional |
| CMS editor (FE-16) | SHOULD | DB-07 seeds the content |

## 3. The MVP investigation workflow (must work end to end)

```mermaid
flowchart LR
    S1["1 Content enters<br/>(report link or investigator URL)"] --> S2["2 Extract content<br/>+ public account"]
    S2 --> S3["3 AI analysis"]
    S3 --> S4["4 Store original<br/>+ metadata + hashes"]
    S4 --> S5["5 Reviewer examines"]
    S5 --> S6["6 Decision recorded"]
    S6 --> S7["7 PDF evidence report"]
```

| Step | What happens | Endpoints (doc 07) | Tables (doc 06) | Pages (README §3.8a) | Tasks |
|------|--------------|-------------------|-----------------|---------------------|-------|
| 1 | A reporter submits a YouTube comment URL via `/report`, **or** an investigator starts a `COLLECT_URL` / `SCAN_VIDEO_COMMENTS` job | `POST /uploads`, `POST /incidents`, `POST /collection/jobs` | incidents, incident_links, stored_files, collection_jobs, jobs | P-09, P-10, P-R08 | BE-04, BE-05, BE-07, FE-08, FE-09, FE-14, BE-02 |
| 2 | The worker calls the YouTube API (`comments.list`/`commentThreads.list`, `channels.list`) and extracts fields; missing ones stay null | (worker) `GET /content-items/{id}`, `GET /accounts/{id}` | public_accounts, content_items | P-R07, P-R16 | OS-01, OS-02, OS-03, OS-04 |
| 3 | Language ID → encoder → LLM → fusion → explanation and limitations; auto evidence for abusive items | `POST /classifications/runs`, `GET /content-items/{id}/classifications` | classification_runs, classifications, evidence_records | P-R06, P-R07 | AI-01…AI-04, AI-06, AI-08, EV-03 |
| 4 | Canonical JSON → SHA-256 → snapshot chain; raw JSON in the `raw` bucket; manifest hash | `GET /evidence/{id}/manifest` | content_snapshots, stored_files, evidence_records | P-R07 | EV-01, EV-02, SEC-01 |
| 5 | The investigator claims the item, opens the original source (logged), uploads a screenshot, reads the AI panel and the account panel | `POST /evidence/{id}/claim`, `POST /content-items/{id}/source-check`, `POST /evidence/{id}/files` | evidence_records, evidence_files, audit_logs | P-R06, P-R07 | BE-09, FE-12, FE-13, EV-04 |
| 6 | Decision with rationale + attestation; notes with assertion types | `POST /evidence/{id}/reviews`, `POST /evidence/{id}/notes` | reviews, evidence_status_history, investigation_notes | P-R07 | BE-09, EV-04, FE-13 |
| 7 | PDF report generated, hashed, downloaded; integrity verified | `POST /reports`, `GET /reports/{id}/download`, `POST /evidence/{id}/verify-integrity`, `POST /reports/verify` | reports, report_items, stored_files | P-R09, P-R07 | EV-05, EV-07, EV-08, FE-14 |

## 4. Demo mode and ethical demo design

### 4.1 Two demo paths

| Path | Source mode | What it shows | When used |
|------|-------------|---------------|-----------|
| **Live path (primary)** | `API_LIVE` | Real YouTube Data API collection from a **video the team owns**. All comments were posted by **team members from their own accounts**, using team-written abusive-style text, plus non-abusive, quoted, testimony and educational examples | Main demo |
| **Fixture path (fallback)** | `DEMO` | The same workflow on team-written synthetic fixtures loaded by `DemoConnector` (`DEMO_LOAD` job) | Network, quota or API failure |

**Why the live path uses a team-controlled video.** It is strongly recommended because it is the only way to show *real* live API collection without:
- processing real people's content and account data without a lawful basis (Proclamation 1321/2024, doc 12);
- pointing an "abuser detection" tool at real, unconsenting account holders on stage.

The team members whose channels appear consent in writing to being shown as the "account" in the demo.

### 4.2 Rules (binding)

1. **Fixtures are synthetic and team-written.** They never copy, paraphrase or quote real people's comments, and never use real usernames, real channel IDs or real faces. Fixture account IDs use an obviously fake pattern: `UC_DEMO_xxxxxxxx`, `@demo_account_01`.
2. Every fixture row has `is_demo=true` and `source_mode=DEMO`. Every DEMO view shows the **red banner** "DEMONSTRATION DATA — not real, not live collection" (doc 11), and DEMO PDFs carry a watermark on every page.
3. DEMO data is **never** described as live OSINT, in the UI or the pitch. The presenter says it aloud when the fallback path is used.
4. Live-path comments are `API_LIVE`. They are real API data, so the 30-day refresh rule applies to them too.
5. Abusive example text is mild and illustrative (insult or derogation level). It contains no slurs targeting real ethnic groups and no explicit sexual content. Indicators can still be shown.
6. Demo and real data cannot be mixed in one report (doc 07 §10.1).
7. `demo_mode_visible=false` hides DEMO data and blocks `DEMO_LOAD` entirely. It must be set to false in any future production deployment.

### 4.3 Live-path preparation (Phase 0, doc 17)

- Create a YouTube channel owned by the team. Upload a short neutral video (e.g. a 30-second talk about digital safety).
- Set comment moderation so that comments are not "held for review".
- Post about 30 comments from 3–4 team accounts:
  - about 10 abusive-style (across categories);
  - about 5 quoted abuse or victim testimony;
  - about 5 educational;
  - about 5 legitimate criticism or disagreement;
  - about 5 neutral;
  - 2–4 in Amharic (written and checked by a native speaker).
- Record the expected label for each comment (this becomes part of the AI-01 contrast set).
- Capture screenshots of 3 comments for the manual-screenshot step.

## 5. Demo script (≈ 6½ minutes)

| Time | Screen (page ID) | Presenter action | Point made |
|------|------------------|------------------|-----------|
| 0:00–0:30 | — (slide) | Problem: CIR found online abuse of Ethiopian women "normalized to the point of invisibility"; UN Women definition | Why this matters (cite sources on the slide) |
| 0:30–1:15 | P-01 Home → P-03 Topic (Sextortion) → P-05 Case study | Scroll the home page; open one topic; show a case with sources and a content warning | Human-centred public side; facts separated from interpretation |
| 1:15–1:50 | P-07 Assistant | Ask: "I keep receiving unwanted sexual messages on Instagram even after blocking. What should I do?" Then type an immediate-danger message → the emergency card appears | RAG with citations; safety filter; nothing stored |
| 1:50–2:30 | P-09 → P-10 | Submit an anonymous report with the team video's comment URL and one screenshot; show the reference + tracking code; show P-11 Track | Anonymous, consent-based reporting |
| 2:30–3:00 | P-R01 → P-R02 → P-R03 | Investigator logs in with TOTP; the dashboard shows the new incident | Restricted environment; MFA; separate visual identity |
| 3:00–3:40 | P-R08 | Start `SCAN_VIDEO_COMMENTS` on the team video; the job completes (~30 items; units used shown) | Live official-API collection, targeted not mass |
| 3:40–4:40 | P-R06 → P-R07 | Queue shows flagged items. Open one: original text; **AI panel** (category, score, indicators highlighted, explanation, limitations, disclaimer); the "models disagree" badge on a quoted-abuse example; **account panel** with the "account ≠ person" disclaimer | Context-aware AI; honest limits; account identification |
| 4:40–5:20 | P-R07 | Claim → "Open original source" (logged) → upload screenshot → decide `RELEVANT_EVIDENCE` with rationale + attestation; add a `HUMAN_OBSERVATION` note | Human makes the decision |
| 5:20–6:00 | P-R09 | Generate the PDF; open it: sections, hashes, "AI detection is not a legal finding" | Structured evidence report |
| 6:00–6:30 | P-R07 / P-R10 | Click **Verify integrity** → PASS; show the audit log entries for the view, review and download | Chain of custody; accountability |
| 6:30 | — | Closing: roadmap (partner organisation, Amharic evaluation, Telegram research) | Realistic path forward |

**Fallback.** If live collection fails at 3:00, run `DEMO_LOAD`. The red banner appears; the presenter says "this is our labelled demonstration dataset" and continues unchanged.

## 6. Alignment with likely judging criteria

| Criterion (typical) | Evidence in the MVP |
|---------------------|---------------------|
| Innovation | Context-aware two-model classifier with disagreement surfaced; evidence chain with hashes plus PDF verification |
| Technical execution | Working end-to-end flow on real APIs; tests; CI |
| Impact / relevance | Ethiopia-first content; sourced statistics; verified local resources |
| Ethics & responsibility | Human-in-the-loop, account ≠ person, no public exposure, demo honesty, data minimisation, 30-day policy compliance |
| Usability / design | Two distinct visual identities; accessible; mobile-first public site |
| Feasibility / sustainability | Honest platform limits; roadmap with a partner organisation and legal steps |

## 7. Explicitly cut (and why)

| Cut | Reason |
|-----|--------|
| Keyword-wide monitoring of all platforms | No lawful API access for this team; would be mass surveillance; contradicts A-02 |
| Automated headless-browser screenshots / scraping | YouTube Developer Policies prohibit scraping; other platforms' ToS similar |
| Real-world identity resolution, cross-platform linking, IP or geolocation inference | Deanonymisation; brief forbids it |
| Public "offender" lists, account pages or counts | Brief forbids; defamation and retaliation risk |
| Facebook/Instagram/TikTok API connectors | Research-only access (Meta Content Library, TikTok Research API); Ethiopia not an eligible TikTok region |
| Reddit connector | Approval required; third-party reports say new requests are closed (verify); low Ethiopian relevance |
| Real survivor data in the hackathon | No data controller or legal basis yet (D-02, D-03) |
| Email notifications to reporters | Reveals that a report exists to anyone with mailbox access |
| Training a custom model from scratch | No data or time; pretrained + fine-tune only |

## 8. Scope-cut ladder (drop from the top if behind)

Checkpoints: **T+36 h** (72 h plan) or **T+24 h** (48 h plan). If the MVP workflow test (TST-03) is not passing by the checkpoint, apply cuts in order until it is projected to pass.

| Order | Cut | Effect on demo |
|-------|-----|----------------|
| 1 | All SHOULD tasks (AI-05, OS-05, EV-06, FE-16, BE-11) | None |
| 2 | Dashboard time-series, custom role editor UI, Amharic UI strings | Minor |
| 3 | Info-request reply UI on the tracking page (keep the endpoint) | Minor |
| 4 | Case studies reduced to 3, guides to 5, topics keep all 10 but with shorter text | Less depth |
| 5 | `SCAN_VIDEO_COMMENTS` → only `COLLECT_URL` on single comments | Weaker detection story |
| 6 | Assistant streaming → non-streamed response | Cosmetic |
| 7 | LLM classifier → encoder-only with keyword-free explanation template | Lose context flags; must state so in the demo |
| **Never cut** | MFA, RBAC, audit log, AI disclaimer, demo banner, file validation, hashing + integrity verify, human review step, consent | These define the product's integrity |

**48-hour variant.** Start with cuts 1–3 already applied. Assistant and dashboard each get one owner, time-boxed to 4 h.

## 9. MVP definition of done

The MVP is done when **all** of the following are true:

1. TST-03 (Playwright) runs the full 7-step workflow on the live path **and** on the DEMO path, and passes on the demo host.
2. All MUST tasks meet their acceptance criteria in doc 13.
3. The authorization matrix test (TST-04) passes for every restricted endpoint: no public access to any restricted data.
4. The AI evaluation report (AI-07) is generated. The About page (P-13) states measured performance per language, and "not evaluated" where applicable.
5. All public statistics, organisations and phone numbers trace to the README §5 reference register with a `last_verified_at` date.
6. `docker compose up` from a clean checkout plus the seed command produces a working system in ≤ 15 minutes (DEP-01, DEP-03).
7. A backup has been restored successfully once (doc 16 §5).
8. The demo has been rehearsed twice, including the fallback path (DEP-04).


---

## 10. Continuous Screen Recording & Brand Identity Addendum

- **Live Screen Recording (`REC-01`, `REC-02`, `REC-03`)** is promoted to **MUST** as the primary manual evidence-capture workflow for desktop browsers, with existing manual screenshot/file upload retained as fallback.
- **Mobile Limitation:** Native mobile screen recording is out of MVP scope due to mobile browser `getDisplayMedia` restrictions; mobile users are guided to the manual upload fallback.
- **Visual Brand Identity:** All public and restricted surfaces use the Warm Oxblood Burgundy (`#59171B`) + Peach Cream (`#FED7B8`) + Terracotta gradient palette (with Dark Espresso `#200508` + Dusty Rose `#8C484E` dark variant) and the illustrated woman's face SafeVoice logo.
