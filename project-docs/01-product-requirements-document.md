# Document 1 — Product Requirements Document (PRD)

> Related: [README (canonical vocabulary, decisions, sources)](README.md) · [02 SRS](02-software-requirements-specification.md) · [03 Functional requirements](03-functional-requirements.md) · [04 NFRs](04-non-functional-requirements.md) · [09 OSINT strategy](09-osint-collection-strategy.md) · [12 Security & privacy](12-security-and-privacy-specification.md) · [14 MVP scope](14-mvp-scope-and-prioritization.md)

## 1. Problem statement

Technology-facilitated gender-based violence (TFGBV) is defined by UN Women as "any act that is committed, assisted, aggravated, or amplified by the use of information communication technologies or other digital tools, that results in or is likely to result in physical, sexual, psychological, social, political, or economic harm, or other infringements of rights and freedoms" ([UN Women FAQ](https://www.unwomen.org/en/what-we-do/ending-violence-against-women/faqs/tech-facilitated-gender-based-violence)).

### 1.1 Evidence of the problem (sourced; every figure below can be shown on the public site)

| Finding | Scope | Source |
|---------|-------|--------|
| Between 11% and 60% of women have experienced technology-facilitated violence (the range reflects differing study methods) | Global | UN Secretary-General report (2024), cited in the UN Women FAQ |
| 28% of women in a five-country study experienced online violence | Sub-Saharan Africa | APC / Pollicy, *Alternate Realities, Alternate Internets*, cited in the UN Women FAQ |
| In that study, 66.4% blocked or deleted perpetrators, 12.6% reported to platforms, and **2.2% reported to authorities** | Sub-Saharan Africa | UN Women FAQ |
| 73% of women journalists experienced online violence in the course of their work | Global | UNESCO study, cited in the UN Women FAQ |
| 85% of women have witnessed harassment and online violence against other women | Global (EIU, 2021) | [EIU press release](https://prnewswire.com/news-releases/85-of-women-have-witnessed-harassment-and-online-violence-finds-new-research-from-the-economist-intelligence-unit-301244311). The companion "38% personally experienced" figure is *verify*: do not publish until it is checked against the primary report |
| Over 78% of women interviewed reported fear or anxiety after online abuse. Facebook was cited as the worst platform, and abuse also occurs on Telegram and X. More than 2,000 inflammatory keywords were identified across Amharic, Afaan Oromo, Tigrigna and English | Ethiopia | CIR, *Silenced, Shamed, Threatened* (2024), as reported by [VOA, 10 May 2024](https://www.voanews.com/a/online-abuse-silences-women-in-ethiopia-study-finds/7606615.html) |
| In comments targeting women and girls on TikTok and YouTube: insults 44.9%, alleged inferiority 25.8%, presumed association 19.8%, threats 9.6%. Threats were more frequent on YouTube (16.4%) than on TikTok (9.8%) | Ethiopia | CIR, [*No Safe Scroll* (April 2025)](https://www.info-res.org/app/uploads/2025/04/CIR-TFGBV-in-Ethiopia_TikTok-YouTube_English.pdf) |
| 93% of TikTok users and 87% of YouTube users among CIR workshop participants had seen gendered hate, but only 47% and 40% respectively reported it | Ethiopia (workshop sample, not national) | CIR, *No Safe Scroll* (2025) |

### 1.2 The gaps this product addresses

1. **Evidence gap.** Survivors rarely report, and when they do, what they bring is often an unstructured screenshot. Content then gets deleted, and the platform account behind it becomes untraceable. The 2.2% rate of reporting to authorities reflects, among other things, the absence of usable evidence.
2. **Analyst capacity gap.** Organisations that support survivors cannot manually read thousands of comments under a targeted video. Even so, CIR's study collected about 7.8 million YouTube comments from 160 channels.
3. **Awareness gap.** Abuse is normalised "to the point of invisibility" (CIR, via VOA). Many people lack plain-language explanations, practical safety steps and verified local help contacts.
4. **Language gap.** Most moderation tooling is English-first. Gendered abuse in Ethiopia occurs heavily in Amharic, Afaan Oromo and Tigrigna.

## 2. Vision

> A trusted, survivor-centred platform that helps people in Ethiopia understand and respond to online gender-based violence. It turns specific, publicly visible abuse into **structured, reviewable, integrity-protected evidence** that authorised human reviewers can act on.

One-line pitch: *Learn, report, preserve — with AI that helps humans review, never replaces them.*

## 3. Goals and non-goals

### 3.1 Goals

| ID | Goal | Measured by (§9) |
|----|------|-------------------|
| G1 | Give the public accessible, accurate, Ethiopia-relevant education on 10 forms of TFGBV | Topic pages published, reviewed and sourced |
| G2 | Let anyone report an incident safely and anonymously and get a reference number | Report completion rate, zero PII leaks |
| G3 | Turn a submitted or investigator-supplied URL into a structured record of content plus public account information | Successful extraction rate for supported URLs |
| G4 | Use AI to **prioritise** likely abuse for human review, with visible limits | Precision/recall on the evaluation set; reviewer agreement rate |
| G5 | Preserve evidence with integrity verification and a full chain of custody | 100% of evidence passes integrity verification; audit chain intact |
| G6 | Produce a professional evidence report that keeps allegation, AI output, human observation and established fact separate | Report review by a legal-aid partner |
| G7 | Demonstrate the complete 7-step investigation workflow at the hackathon with real (or clearly labelled demo) data | Demo script (doc 14) passes end to end |

### 3.2 Non-goals (explicit; these are product guarantees, not deferred features)

| ID | Non-goal | Why |
|----|----------|-----|
| NG1 | **No platform-wide or keyword-wide surveillance.** No continuous monitoring of hashtags, keywords or populations | Not lawful or feasible for this team (README §2). It also creates mass-surveillance risk in a context where hate-speech law has been criticised for misuse ([Article 19](https://www.article19.org/resources/ethiopia-hate-speech-and-disinformation-law-must-not-be-used-to-supress-the-criticism-of-the-government)) |
| NG2 | **No deanonymisation.** The system never attempts to identify the human behind an account (no cross-platform linking, no IP or location inference, no facial recognition, no OSINT "people search") | Brief, Module K. Doc 12 §3 |
| NG3 | **No public offender listing**, leaderboard or "name and shame" feature. Account data never appears on public routes | Brief, Module P. README A-09 |
| NG4 | **No automated verdicts.** AI output is never presented as a finding of wrongdoing or a legal conclusion | Brief, Module M |
| NG5 | **No collection that bypasses access controls**: no login-walled scraping, no fake accounts, no headless-browser scraping of YouTube | Platform terms. README §2.8 |
| NG6 | **No legal advice.** The assistant gives general information and signposts to legal-aid organisations | Brief, Module F |
| NG7 | No storage of assistant conversations | Data minimisation |

## 4. Users and personas

### 4.1 Public visitor — "Hana", 24, university student, Addis Ababa
- **Context:** Uses Telegram, TikTok and Instagram on a mid-range Android phone with intermittent mobile data. Reads English and Amharic.
- **Needs:** Understand whether what her friend is experiencing "counts" as abuse; find practical privacy steps; know where to get help.
- **Fears:** Being seen browsing the site; complicated legal language.
- **Design implications:** Mobile-first, fast on low bandwidth, a **quick-exit** button, Amharic UI strings (D-07), no login, a non-police visual tone.

### 4.2 Reporter / survivor — "Meron", 31, journalist who posts political commentary on YouTube
- **Context:** Receives sexualised and threatening comments under her videos. She has screenshots but no system for them.
- **Needs:** Submit links and screenshots without creating an account; get a reference; learn how to preserve evidence; optionally be contacted.
- **Fears:** Retaliation, exposure of her identity, being told it is her fault.
- **Design implications:** Anonymous by default; optional contact only with explicit consent; trauma-informed copy; an immediate-danger path; a tracking page that shows status only.

### 4.3 Investigator / authorised reviewer — "Dawit", paralegal at a partner legal-aid organisation (*D-02 partner to be confirmed*)
- **Context:** Works on a laptop. Handles 10–30 cases a month. Not a data scientist.
- **Needs:** A triaged queue; to see the original content, account information and source link in one place; to understand why the AI flagged something; to record a defensible decision; to export a report a lawyer can use.
- **Fears:** Missing a threat; relying on a wrong AI call; evidence disappearing.
- **Design implications:** A dense but calm professional UI; AI/human/fact separation at every step; the source-check button; integrity verification; mandatory MFA.

### 4.4 Administrator — "Selam", programme manager at the operating organisation
- **Needs:** Invite and vet investigators; manage educational content, case studies and resources; monitor jobs, quotas and audit logs; handle deletion requests and legal holds.
- **Design implications:** Admin pages inside the restricted shell; every sensitive action audited; settings exposed as typed feature flags.

```mermaid
flowchart LR
    V[Public visitor] -->|reads| PUB[Learn · Stories · Safety · Support · Assistant]
    R[Reporter] -->|submits| REP[Report form → reference + tracking code]
    R -->|checks| TRK[Track status]
    I[Investigator] -->|reviews| Q[Review queue → Evidence → Decision → Report]
    I -->|collects| COL[Collection: URL / scoped scan / manual capture]
    A[Administrator] -->|manages| ADM[Users · Roles · CMS · Settings · Audit · Deletion]
    REP --> Q
    COL --> Q
```

### 4.5 Key user journeys

```mermaid
journey
    title Reporter journey (Meron)
    section Learn
      Lands on home from a friend's link: 4: Reporter
      Reads "Online sexual harassment" topic: 4: Reporter
      Reads "Preserving digital evidence" guide: 5: Reporter
    section Report
      Opens /report, chooses YouTube: 4: Reporter
      Pastes 2 comment links + uploads 3 screenshots: 3: Reporter
      Skips contact details, accepts privacy notice: 4: Reporter
      Receives reference + tracking code: 5: Reporter
    section Follow up
      Checks /track a week later, sees "In review": 4: Reporter
```

```mermaid
journey
    title Investigator journey (Dawit) — MVP workflow
    section Intake
      Sees new incident notification: 4: Investigator
      Opens incident, links auto-collected from YouTube: 5: Investigator
    section Review
      Opens evidence item, reads original + account panel: 4: Investigator
      Reads AI category, indicators, limitations: 4: Investigator
      Clicks "Open original source", confirms visible: 4: Investigator
      Uploads own screenshot, records decision + rationale: 4: Investigator
    section Output
      Generates PDF report, verifies hash: 5: Investigator
```

## 5. Critical challenges to the original brief

The brief asked us to challenge unrealistic assumptions. These changes are binding. The rationale is in README §2, doc 09 and doc 12.

| # | Original assumption | Reality (researched) | What we do instead |
|---|---------------------|----------------------|--------------------|
| 1 | Collect public content from YouTube, Reddit, X, Facebook, Instagram, TikTok | Meta Content Library requires a qualified academic or non-profit research institution. The TikTok Research API's eligible regions do not include Ethiopia. Reddit requires approval for every new client, and new public requests are reported closed (third-party report, *verify*) | **Targeted, URL-driven collection.** YouTube API (MUST), X pay-per-use (SHOULD), **Manual Capture** for everything else |
| 2 | "Identify potentially abusive content" across platforms | Broad monitoring is surveillance, is legally risky and cannot be built with available APIs | Detection runs only on content that enters through a report, an investigator URL, or a **scoped scan of one YouTube video's comments** |
| 3 | Preserve evidence indefinitely | YouTube API data may be stored for at most 30 days without refresh, and may not be scraped or screenshotted automatically | Platform copies are refreshed or purged. **Human-captured screenshots** are the durable evidence (D-04) |
| 4 | Multilingual AI (English + Amharic + others) | Amharic datasets are small (AfriHate ≈ 5k tweets; UHH ≈ 15k) and focus on general hate, not gendered harassment. The best published Amharic macro-F1 is ≈ 0.75 | English is the primary evaluated language. Amharic is "experimental" until AI-07 measures it. No language is claimed without measured metrics |
| 5 | Send everything to a powerful LLM | Survivor content sent to a foreign API is a cross-border personal-data transfer under Proclamation 1321/2024 | LLM for the public assistant and demo data. Local-only for real restricted data until D-03/D-05 are resolved |
| 6 | Automatic screenshots / archiving | Headless scraping violates YouTube's policies. Public archiving republishes the abuse | Human screenshots are uploaded. Wayback archiving is an admin-only action (SHOULD) |
| 7 | Real individual survivor stories on the site | Few Ethiopian individual cases are documented with consent, and re-telling them can harm survivors | Mostly **research-pattern** pages from credible studies (§6) |

## 6. Case study content strategy ("Real Stories, Real Impact", Module C)

### 6.1 Two kinds of case page (`case_studies.case_kind`)

| Kind | What it is | When to use | Requirements |
|------|-----------|-------------|--------------|
| `INDIVIDUAL_CASE` | A specific, publicly documented incident affecting an identifiable or anonymised person | Only when a credible source (UN body, Amnesty, HRW, recognised journalism, court record) documents it **and** publishing does not increase risk to the survivor | ≥ 1 `FACTS` source; anonymised unless the person is a public figure who has spoken publicly about it themselves; content warning; no reproduction of the abusive content or images; facts and interpretation separated |
| `RESEARCH_PATTERN` | A documented *pattern* of abuse drawn from published research (e.g. "Women in leadership face sexualised discrediting on YouTube and TikTok") | The default for seed content. It makes the human impact concrete without exposing anyone | ≥ 1 `FACTS` source (the study); illustrative descriptions paraphrased from the study, never fabricated; quotes only when verbatim in the source and attributed |

**Why mostly research patterns at launch:**
1. The brief forbids invented incidents, and the team has no survivor-consent process yet.
2. CIR's Ethiopian reports deliberately anonymise usernames and describe patterns. Re-identifying people from them would be harmful.
3. Pattern pages can be fully verified against a single PDF, which is fast for a hackathon content team.
4. Individual cases can be added later through the CMS, with `fact_check_status=VERIFIED` enforced (doc 06 §5.3).

### 6.2 Editorial rules (enforced by CMS validation where possible)

1. **No invention.** No made-up names, quotes, numbers, dates or outcomes. "Not publicly documented" is an acceptable value for the outcome.
2. **Facts vs interpretation.** `what_happened_md` and `impact_md` contain only what sources state. `lessons_md` is rendered under the heading "What we can learn (our interpretation)".
3. **Anonymity by default** (`anonymised=true`). Strip identifying details unless the person is a public figure who publicly discussed their own experience, and even then link to their statement rather than restating details.
4. **Content warnings** are required when a page describes sexual violence, threats, image-based abuse or self-harm.
5. **No harmful reproduction.** Never embed or quote the abusive content beyond what is needed to understand the pattern. Never include intimate images or screenshots of abuse.
6. **Source quality ladder.** UN agencies, Amnesty, HRW, recognised digital-rights organisations and peer-reviewed research come first. Credible investigative journalism is accepted. Social media posts are not accepted as sole sources.
7. **Two-person rule.** The author and the fact-checker must be different people (recorded via `reviewed_by`).
8. **Review date.** `last_reviewed_at` is shown on the page. Pages are re-reviewed every 12 months.

### 6.3 Candidate seed list (priority: Ethiopia → Africa → international)

None of these has been written yet. "Verified" in the last column means the source exists and was accessed during research (2026-12-04). The page text must still be fact-checked against the source before publishing.

| # | Proposed title | Kind | Region | Source | Status |
|---|---------------|------|--------|--------|--------|
| C1 | "Silenced, shamed, threatened: how online abuse pushes Ethiopian women out of public life" | RESEARCH_PATTERN | ETHIOPIA | CIR (2024) [PDF](https://www.info-res.org/app/uploads/2024/11/CIR_Silenced-Shamed-and-Threatened.pdf); [VOA coverage](https://www.voanews.com/a/online-abuse-silences-women-in-ethiopia-study-finds/7606615.html) | Source verified via VOA; read the full PDF before writing (*verify* details) |
| C2 | "Women in leadership and media: sexualised discrediting on YouTube and TikTok" | RESEARCH_PATTERN | ETHIOPIA | CIR *No Safe Scroll* (2025) [PDF](https://www.info-res.org/app/uploads/2025/04/CIR-TFGBV-in-Ethiopia_TikTok-YouTube_English.pdf) | Source verified |
| C3 | "Feminist advocates targeted with false accusations and dangerous labels" | RESEARCH_PATTERN | ETHIOPIA | CIR *No Safe Scroll* (2025): feminists accused of foreign influence and falsely linked to illegal identities, carrying offline risk | Source verified. Handle with extra care: describe the risk, not the slurs |
| C4 | "When gender meets ethnicity and religion: intersectional online hate in Ethiopia" | RESEARCH_PATTERN | ETHIOPIA | CIR *No Safe Scroll* (2025): intersectional hate; attacks on Muslim women over hijab during a school controversy; a channel publishing personal details of targeted people (doxxing) | Source verified |
| C5 | "Women in sport mocked and belittled online" | RESEARCH_PATTERN | ETHIOPIA | CIR *No Safe Scroll* (2025) | Source verified |
| C6 | "One in three? What African women report about online violence" | RESEARCH_PATTERN | AFRICA | APC / Pollicy *Alternate Realities, Alternate Internets* ([Pollicy](https://medium.com/pollicy/alternate-realities-alternate-internets-feminist-research-for-a-feminist-internet-4fd979380fd3)); 28% figure via the UN Women FAQ | Figure verified via UN Women. Read the primary report (*verify*) |
| C7 | "Women journalists under attack online" | RESEARCH_PATTERN | INTERNATIONAL | UNESCO study (73%), cited in the UN Women FAQ | Primary UNESCO/ICFJ report link to be added (*verify*) |
| C8 | Individual Ethiopian case(s) | INDIVIDUAL_CASE | ETHIOPIA | None identified with adequate documentation during research | **Open.** Do not create until a source meeting §6.2 rule 6 is found |

MVP target: at least **3 published pages** (C1, C2 and one of C3–C6). Doc 14 has the list.

### 6.4 Candidate homepage statistics (`system_settings.home_stats`)

Each entry is stored as `{value, label, source_title, source_url, year}`. The source link is rendered under each number.

| Value | Label | Source | Year | Status |
|-------|-------|--------|------|--------|
| 85% | of women have witnessed online harassment or violence against other women | EIU via [PR Newswire](https://prnewswire.com/news-releases/85-of-women-have-witnessed-harassment-and-online-violence-finds-new-research-from-the-economist-intelligence-unit-301244311) | 2021 | Verified (headline) |
| 28% | of women in a five-country African study experienced online violence | APC/Pollicy via [UN Women FAQ](https://www.unwomen.org/en/what-we-do/ending-violence-against-women/faqs/tech-facilitated-gender-based-violence) | 2020 (*verify year*) | Verified |
| 2.2% | of those African women reported it to authorities | UN Women FAQ | — | Verified |
| 78%+ | of Ethiopian women interviewed felt fear or anxiety after online abuse | CIR via [VOA](https://www.voanews.com/a/online-abuse-silences-women-in-ethiopia-study-finds/7606615.html) | 2024 | Verified |
| 2,000+ | inflammatory keywords identified across four Ethiopian languages | CIR via VOA | 2024 | Verified |

### 6.5 Candidate resource directory seed (Module E)

| Name | Type | Details to publish | Source | Status |
|------|------|-------------------|--------|--------|
| Ethiopian Women Lawyers Association (EWLA) | `LEGAL_AID` | Address: near Bulgaria Mikael Church, Mexico, Kirkos Subcity, Addis Ababa. Tel +251-11-508783. info@ewla-et.org. https://ewla-et.org/ | [UK FCDO page (updated 16 Dec 2025)](https://www.gov.uk/government/publications/ethiopia-information-for-survivors-of-rape-and-sexual-assault/ethiopia-information-for-survivors-of-rape-and-sexual-assault); [ewla-et.org](https://ewla-et.org) | Verified from FCDO. Re-confirm the phone number with EWLA before launch (the number has fewer digits than a typical Addis landline: *verify*) |
| Ethiopian Police (emergency) | `EMERGENCY` | 991. Press 1 for Federal Police outside Addis Ababa, 2 for Addis Ababa Police | UK FCDO page above | Verified |
| Setaweet | `WOMENS_RIGHTS` | Website https://setaweet.com. No contact numbers until confirmed | [setaweet.com](https://setaweet.com) | Website verified. Services and contacts *verify* |
| Ambulance / other hotlines | `EMERGENCY` | — | Not confirmed in research | **Do not publish** until verified from an official source |
| Platform reporting pages (YouTube, X, Facebook, Instagram, TikTok, Telegram) | `PLATFORM_REPORTING` | Official help-centre URLs | Platform help centres | *verify* each URL at content-entry time |

## 7. Product principles

1. **Survivor first.** Every flow is designed so that a frightened person can complete it on a phone in a few minutes without exposing themselves.
2. **Human decides.** AI ranks and explains; people decide. The words "AI detection — requires human review" appear wherever AI output appears.
3. **Separate what kind of claim each statement is.** Allegation, AI detection, human observation and established fact are tagged separately (README §3.4).
4. **Honest data.** Unknown means `null` and "Not available from source". Demo data is always labelled. Nothing simulated is presented as live.
5. **Minimum necessary.** Collect, keep and show only what the task requires. Then delete it on schedule.
6. **Accountable access.** Every view of sensitive data is logged in a tamper-evident chain.
7. **Supportive, not surveillance.** The public site looks and feels like a support organisation, not a police portal.

## 8. Scope summary by module

| Module | Summary | MVP priority |
|--------|---------|--------------|
| A Home | Explainer, sourced stats, featured stories, report CTA, how it works, support links | MUST |
| B Awareness | 10 topic pages with the 9 required sections. ≥ 3 fully written at the hackathon; the other 7 listed as "coming soon" or in short form | MUST (≥ 3) |
| C Real Stories | Case/pattern library, ≥ 3 pages, content warnings, sources | MUST (≥ 3) |
| D Digital safety | 10 guides; ≥ 3 at launch (evidence preservation, account security, reporting to platforms) | MUST (≥ 3) |
| E Resource directory | Searchable, verified entries with `last_verified_at` | MUST |
| F AI assistant | RAG over curated content, emergency mode, no storage | MUST (basic) |
| G Incident reporting | Anonymous multi-step form, uploads, reference + tracking code, status tracking | MUST. Reply-to-info-request and self-service deletion: SHOULD |
| H OSINT collection | YouTube URL + scoped scan, Manual Capture, Demo mode; X connector | MUST (X: SHOULD) |
| I Content extraction | Normalised fields, null handling, raw snapshot | MUST |
| J AI detection | Encoder + LLM, categories, context flags, indicators, explanation, limitations | MUST. Amharic fine-tune: SHOULD |
| K Account identification | Public account panel from platform data only | MUST |
| L Evidence preservation | Evidence records, hashing, manifests, chain, integrity verification | MUST. External archive: SHOULD |
| M Human verification | Claim → review → decision with rationale, notes with assertion types, info requests | MUST |
| N Reports | PDF evidence report with integrity appendix | MUST |
| P Dashboard | Counters, category and platform breakdowns, recent activity | MUST. Time series: SHOULD |
| U Administration | Users, roles, settings, audit, jobs, deletion requests, CMS | MUST (CMS full editor: SHOULD; seed via fixtures at the hackathon) |

## 9. Success metrics

### 9.1 Hackathon (demo day)

| Metric | Target |
|--------|--------|
| The 7-step MVP workflow (doc 03 FR-E2E-01) runs live on a real public YouTube comment | Passes without manual DB edits |
| Demo-mode fallback | Available, and labelled on every screen |
| Public pages complete | Home + ≥ 3 topics + ≥ 3 stories + ≥ 3 guides + directory + assistant + report + track |
| Evidence integrity | `verify-integrity` returns PASS. A tampered-file demo returns FAIL |
| AI evaluation | Published English metrics on the contrast set + EDOS test sample (doc 08). Amharic metrics reported honestly, even if weak |
| Security basics | MFA enforced; the authz matrix test (TST-04) passes; no PII in logs |
| Accessibility | axe: zero critical violations on public pages |

### 9.2 Six months post-hackathon (with an operating partner, D-02)

| Metric | Target |
|--------|--------|
| Operating partner signed, data controller registered under Proclamation 1321/2024 | Done |
| Topic pages in English + Amharic | 10 + 10 |
| Incidents received and triaged within 5 working days | ≥ 90% |
| Reviewer agreement with AI (English) | Measured monthly; drives retraining |
| AI precision for "abusive" at the operating threshold (English) | ≥ 0.80 on a held-out set |
| Amharic macro-F1 on a gendered-abuse test set | Measured and published; ≥ 0.70 before the "supported" label is shown |
| Security incidents involving reporter data | 0 |
| Resource entries verified within 12 months | 100% |

## 10. Risks and assumptions

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| The platform is misused to target critics or journalists (abuse of "abuse detection") | Medium | Severe | Vetted investigators only (D-08), audit trail, no keyword monitoring, a context-flag for legitimate criticism, human decision required |
| A survivor is harmed by exposure (leak, a tracking message seen by an abuser) | Medium | Severe | Encryption, generic tracking messages, quick exit, no email confirmations by default |
| AI false positives on Amharic or code-switched text | High | High | "Experimental" label, model disagreement shown, human review mandatory |
| YouTube quota or API changes | Low–Medium | Medium | Quota monitor, demo fallback, connector abstraction |
| Legal exposure (data protection, platform terms) | Medium | High | Partner as data controller (D-02), local-only AI for real data (D-05), compliance with the 30-day rule |
| Content team cannot verify enough cases | Medium | Medium | Research-pattern pages; publish fewer rather than unverified pages |
| Hackathon time overrun | High | Medium | Strict MUST list (doc 14), parallel task tracks (doc 13) |

**Assumptions:** the team has a Google Cloud project for a YouTube API key; one Linux host with ≥ 8 GB RAM is available for the demo; an LLM API key is available (or the LLM is disabled); at least one team member can review Amharic text.

## 11. Open questions

All open questions are tracked in [README §4](README.md#4-decision-log). **D-02** (operator / data controller) and **D-03** (hosting region) must be resolved before any real survivor data is accepted in production. **D-05** governs whether the LLM classifier runs on real restricted data. **D-04** governs YouTube retention. D-01, D-06, D-07, D-08, D-09 and D-10 do not block the hackathon.
