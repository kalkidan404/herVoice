# Document 11 — UI/UX Page and Component Specification

> Related: [README §3.8a page IDs](README.md) · [03 Functional requirements](03-functional-requirements.md) · [07 API](07-api-specification.md) · [10 Evidence workflow §8, §10–13](10-evidence-preservation-and-verification-workflow.md) · [12 Security](12-security-and-privacy-specification.md) · Tasks FE-01…FE-17 ([13](13-development-task-breakdown.md))

This document specifies every page, the shared components, the two visual identities, and the UX rules. It is a **specification, not a visual design**: designers and Antigravity agents produce the visuals from it. Page IDs, endpoints and statuses use the canonical names in the README and doc 07.

---

## 1. Experience principles

| Public environment | Restricted environment |
|--------------------|------------------------|
| Safe, warm, human, empowering. "You are not alone, here is what you can do." | Precise, calm, dense, auditable. "What do we know, how do we know it?" |
| No surveillance imagery (no eyes, magnifying glasses, radar, maps of targets, hacker hoodies, padlocks as hero art) | No marketing hero sections; no decorative imagery |
| Reading first: short paragraphs, plain language (target: reading age about 12–14), Amharic where available | Data first: tables, status pills, monospace hashes, keyboard shortcuts |
| Every page offers **Quick exit** and a way to get help | Every view shows **what kind of claim** each item is (assertion type, source mode, AI label) |

### 1.1 Trauma-informed UX rules (binding)

1. **Control:** the user can stop, go back, skip optional questions, or leave (Quick exit) at any step. Nothing is required unless it is necessary.
2. **No surprises:** content warnings appear *before* distressing content, collapsed behind a gate (`ContentWarning`).
3. **No blame:** copy never says "you should have…". Use "Many people…", "You can…", "It's not your fault."
4. **No graphic content** on public pages. Examples of abuse are paraphrased, never real screenshots, and slurs are not reproduced. Amharic slurs are never shown publicly.
5. **Privacy by default:** no tracking pixels and no third-party analytics on public pages (privacy-respecting, self-hosted aggregate counts only, if any). Report form drafts are not stored on the server; a local draft is kept only if the user opts in (see P-09).
6. **Shared-device safety:** Quick exit, a "clear this page from history" explanation, and a neutral `<title>` on sensitive pages (P-09, P-11 use "Form — SafeVoice").
7. **Immediate danger first:** the danger option is always visible on the report form and the assistant, and leads to the `EmergencyCard`.
8. **Honest limits:** we say what the platform cannot do (it cannot remove content, it is not the police, the AI can be wrong).

---

## 2. Visual identity

### 2.1 Public palette (tokens; validate contrast in FE-17)

| Token | Hex | Use | Contrast notes |
|-------|-----|-----|----------------|
| `--pub-bg` | `#FBF7F2` | Page background (warm paper) | — |
| `--pub-surface` | `#FFFFFF` | Cards | — |
| `--pub-ink` | `#2B2330` | Body text | ≈ 14:1 on bg (AAA) |
| `--pub-ink-muted` | `#5E5463` | Secondary text | ≈ 7:1 on bg (AA, AAA for large text) |
| `--pub-primary` | `#7A3E6B` | Primary buttons, links (deep plum) | White text on it ≈ 8:1 |
| `--pub-primary-hover` | `#652F58` | Hover / active | |
| `--pub-accent` | `#E07A5F` | Highlights, illustrations (terracotta). **Not for text on light** | Decorative only (≈ 2.9:1 on bg) |
| `--pub-sage` | `#3D6B5A` | Support / "help" sections | White text ≈ 6:1 |
| `--pub-sand` | `#F1E4D3` | Section bands, callouts | Ink on it ≈ 12:1 |
| `--pub-warning-bg` / `--pub-warning-ink` | `#FFF4D6` / `#6B4E00` | Content warnings | ≈ 8:1 |
| `--pub-danger` | `#B3261E` | Emergency card, Quick exit button | White text ≈ 6.5:1 |
| `--pub-focus` | `#1F6FEB` | 3 px focus ring + 2 px offset | Visible on all surfaces |

All hex values above are **proposals**. FE-17 runs an automated contrast check (axe + a token test script) and adjusts the values to meet WCAG 2.2 AA (4.5:1 for body text, 3:1 for UI and large text).

### 2.2 Restricted palette

| Token | Hex | Use |
|-------|-----|-----|
| `--app-bg` | `#F6F7F9` | Background |
| `--app-surface` | `#FFFFFF` | Panels, tables |
| `--app-ink` | `#16191D` | Text |
| `--app-ink-muted` | `#5B6470` | Secondary |
| `--app-border` | `#D9DEE4` | Rules, table lines |
| `--app-primary` | `#1E4E8C` | Primary actions (navy) |
| `--app-ai-bg` / `--app-ai-ink` | `#EEF0F3` / `#3C4450` | **AI detection panels** (deliberately neutral grey, never alarming red) |
| `--status-new` | `#6B5BD2` | NEWLY_DETECTED |
| `--status-pending` | `#8A6D00` on `#FFF3C4` | PENDING_REVIEW |
| `--status-review` | `#1E4E8C` on `#E3ECF8` | UNDER_REVIEW |
| `--status-relevant` | `#1B6B3A` on `#E2F3E8` | RELEVANT_EVIDENCE |
| `--status-rejected` | `#5B6470` on `#ECEEF1` | REJECTED |
| `--status-incomplete` | `#9A4A00` on `#FDEBD9` | INCOMPLETE |
| `--status-unavailable` | `#7A1F1F` on `#F8E1E1` | SOURCE_UNAVAILABLE |
| `--demo-banner` | `#B3261E` | DEMO banner and watermark |

Status meaning is never carried by colour alone: every pill has a text label and an icon.

### 2.3 Typography

| Role | Font | Notes |
|------|------|-------|
| Latin UI and body (both environments) | **Noto Sans** (or Inter as an option) | Variable weight; same x-height family as Ethiopic for a harmonious mix |
| Ethiopic (Amharic, Tigrinya) | **Noto Sans Ethiopic** | Loaded only when the locale is `am` or the content contains Ethiopic (§8.3) |
| Public headings | **Noto Serif** (Latin) / Noto Serif Ethiopic | Warmth and editorial tone on the public site only |
| Hashes, IDs, raw JSON | **JetBrains Mono** or Noto Sans Mono | Tabular, 0/O distinguishable |

Type scale (rem): 0.875 / 1 / 1.125 / 1.25 / 1.5 / 2 / 2.5. Public body text is 1.0625 rem (17 px) with line-height 1.6. Restricted body text is 0.875 rem (14 px) with line-height 1.45. **Ethiopic text gets +10% size and +0.1 line-height**, because Ethiopic glyphs are visually denser.

### 2.4 Illustration and imagery (public)

- Abstract, warm, collective imagery: hands, plants growing, groups of people from behind or in silhouette, patterns inspired by Ethiopian textile borders (*tibeb*). Commission or design it; do not use a stock "crying woman at a laptop" image.
- No photos of real survivors. No faces in distress. No phones showing abusive messages.
- Icons: Lucide (bundled with shadcn), 1.5 px stroke.

### 2.5 Layout grid and spacing

- 4 px base spacing scale (4, 8, 12, 16, 24, 32, 48, 64).
- Public: a 12-column grid with a max content width of 1120 px, and a reading column of 68 ch maximum. Mobile-first breakpoints `sm 640`, `md 768`, `lg 1024`, `xl 1280`.
- Restricted: a fluid layout with a fixed sidebar (240 px, collapsible to 64 px) and content up to 1600 px. Evidence detail uses a two-column split at `lg`, stacked below that.
- Radius: public 12 px (soft), restricted 6 px. Shadows: public soft, restricted none (1 px borders instead).

### 2.6 Design tokens implementation (FE-01)

Tokens are defined as CSS variables in `app/(public)/theme.css` and `app/(restricted)/theme.css` and mapped into the Tailwind theme (`tailwind.config.ts` → `colors.pub.*`, `colors.app.*`). shadcn/ui components read the semantic tokens (`--primary`, `--background`, …), which each route-group layout sets. Dark mode: SHOULD for the restricted app (reduces eye strain on long reviews); not required for public.

---

## 3. Navigation maps

### 3.1 Public sitemap

```mermaid
flowchart TB
    H[P-01 Home /] --> L[P-02 Learn /learn]
    L --> T[P-03 Topic /learn/slug]
    H --> S[P-04 Stories /stories]
    S --> C[P-05 Case study /stories/slug]
    H --> G[P-06 Safety guides /safety]
    G --> G2[P-06 Guide /safety/slug]
    H --> SU[P-08 Support /support]
    H --> R[P-09 Report /report]
    R --> RS[P-10 Submitted /report/submitted]
    H --> TR[P-11 Track /track]
    H --> AS[P-07 Assistant /assistant]
    H --> AB[P-13 About /about]
    H --> PR[P-12 Privacy /privacy]
    T -.related.-> G2
    T -.help.-> SU
    C -.lessons.-> T
    AS -.suggests.-> T & G2 & SU
```

**Primary nav (header):** Learn · Real stories · Stay safe · Get support · **Report** (primary button) · language switch (EN/አማ) · **Quick exit** (always visible, right-most).
**Mobile:** the header shows the logo, a **Quick exit** button and a menu button. A bottom sticky bar on P-01/P-03/P-06 shows "Report" and "Get support".
**Footer:** About, Privacy, How the AI works (anchor on P-13), Track a report, emergency numbers line.

### 3.2 Restricted sitemap

```mermaid
flowchart TB
    LG[P-R01 Login] --> MF[P-R02 MFA]
    MF --> D[P-R03 Dashboard /app]
    D --> I[P-R04 Incidents]
    I --> ID[P-R05 Incident detail]
    D --> Q[P-R06 Review queue]
    Q --> E[P-R07 Evidence detail]
    ID --> E
    E --> AC[P-R16 Account panel]
    D --> CO[P-R08 Collection]
    CO --> Q
    D --> RP[P-R09 Reports]
    subgraph Admin["Admin only"]
        AU[P-R10 Audit]
        SE[P-R11 Settings & jobs]
        US[P-R12 Users]
        RO[P-R13 Roles]
        CM[P-R14 CMS]
        DR[P-R15 Deletion requests]
    end
    D --> Admin
```

**Sidebar:** Dashboard · Incidents · Review queue (with pending count badge) · Collection · Reports · *Admin section* (shown only with the matching permissions). The top bar has global search (by reference `TFG-…`, `EV-…`, `RPT-…` only), notifications, the user menu (Change password, Log out) and the environment indicator (e.g. "HACKATHON DEMO").

---

## 4. Public pages

Common to all public pages:

- Layout `PublicShell`: Header, `QuickExitButton`, `AssistantLauncher` (floating button, bottom right, hidden on P-07/P-09/P-11) and Footer.
- Pages are server-rendered with ISR (revalidate 300 s) using the 07 §12 endpoints.
- Error state: a friendly message plus links to Support and the emergency numbers. The emergency numbers are static fallback content bundled in the build, so they show even when the API is down.

### P-01 Home — `/`
- **Purpose:** introduce TFGBV and the platform; route people to learn, get help, or report.
- **Access:** public. **Data:** `GET /public/home` (12.9).
- **Sections (in order):**
  1. **Hero:** a one-sentence explanation ("Online abuse against women is real abuse. Learn, stay safe, get support, and report.") with two buttons, *Get support* (secondary) and *Report an incident* (primary), plus a soft illustration.
  2. **What is TFGBV:** a 3-sentence definition quoting UN Women's definition (with citation) and "Learn more" → P-02.
  3. **Why it matters:** 3–4 `StatCard`s from `home_stats`. Each shows value, label, source title and year as a link. No statistic without a source; if none are configured, the section is hidden.
  4. **Real stories, real impact:** 3 `CaseStudyCard`s (featured, Ethiopia first) → P-04.
  5. **Forms of online abuse:** 10 topic chips → P-03.
  6. **How the platform works:** 4 steps ("Learn → Protect → Report → Reviewed by trained people") plus a plain-language AI note ("AI helps reviewers sort reports; people make every decision").
  7. **Get help now:** `EmergencyCard` (compact) plus 3 `ResourceCard`s and a link to P-08.
- **States:** loading — skeleton cards (ISR makes this rare); partial data — each section hides independently.
- **Mobile:** single column, hero buttons full width, stats in a 2×2 grid.
- **A11y:** one `h1`; the stat values are text, not images; the illustration has `alt=""` (decorative).

### P-02 Learn index — `/learn`
- **Data:** 12.1. **Content:** an intro paragraph and 10 `TopicCard`s (title, summary, icon, content-warning marker) in a 1/2/3-column grid, plus a "Not sure what this is? Ask the assistant" callout.
- **Empty:** "Content coming soon" plus support links. **A11y:** cards are links with the full title as the accessible name.

### P-03 Topic page — `/learn/[slug]`
- **Data:** 12.2.
- **Layout:**
  - Breadcrumb, then a `ContentWarning` gate if `content_warning` is set (blur and collapse until the reader chooses "Show content").
  - **Sticky table of contents** on desktop (in-page anchors), collapsed into a "On this page" dropdown on mobile.
- **Sections, in order:** Definition · Explanation · How it happens · Examples (illustrative, paraphrased, each labelled "Example") · Warning signs (checklist style) · Potential consequences · What you can do (numbered actions) · How to preserve evidence (links to the P-06 guide `preserving_evidence`) · Where to get help (`ResourceCard`s from `related_resources` + `EmergencyCard`).
- **Footer of page:** sources list (title, publisher, accessed date), "Last reviewed {date}", related guides, and "Talk this through with the assistant" (opens P-07 with a starter question for the topic).
- **404:** "This page doesn't exist" plus a list of topics.

### P-04 Real Stories, Real Impact index — `/stories`
- **Data:** 12.5. **Header:** title "Real Stories, Real Impact" and an explanation that stories are drawn from published, credible sources and anonymised, plus a link to "How we select stories" (P-13).
- **Filters (chips):** Region (Ethiopia · Africa · International), Type of abuse, Platform. The filters are reflected in the URL query.
- **Cards:** `CaseStudyCard` (title, country flag emoji-free label "Ethiopia", case-kind badge "Documented pattern" or "Individual case", types, content-warning icon). Pagination is "Load more" with 12 per page.
- **Empty filter result:** "No stories match these filters" with a Reset button.

### P-05 Case study — `/stories/[slug]`
- **Data:** 12.6. A `ContentWarning` gate shows first when set.
- **Sections:** Title, Country, Case kind · Background · What happened (marked **"Documented facts"**, with inline source superscripts) · Type(s) of TFGBV (chips linking to P-03) · Platforms involved (only if documented) · Impact · Response/outcome ("Not publicly documented" when empty) · Lessons learned (in a visually distinct box headed **"Our interpretation"**) · Safety and prevention · **Sources** (numbered, each showing what it supports: Facts / Impact / Outcome / Interpretation).
- **Rules:** no names or photos of private individuals. Public figures are named only if the source names them and the case concerns their public role. Each fact paragraph must cite a source.
- **Share:** a "Copy link" button only. There are no social share buttons (avoid trackers and pile-on).

### P-06 Digital safety guides — `/safety`, `/safety/[slug]`
- **Data:** 12.3, 12.4. The index shows 10 guide cards with a platform filter (Facebook, Instagram, TikTok, Telegram, X, YouTube, WhatsApp — as covered by the content).
- **Guide page:**
  - An intro, then a **StepList** of numbered steps with a "Done" checkbox. The checkbox state is kept in localStorage only, wrapped in try/catch.
  - Platform tabs where the steps differ.
  - A "Report to the platform" box with the official reporting links from `platforms.reporting_url`, and "Last reviewed".
- **Print view:** a CSS `@media print` stylesheet so that a guide can be printed or saved as PDF from the browser.

### P-07 AI awareness assistant — `/assistant` (+ launcher drawer)
- **Data:** 14.1 (SSE), 14.2.
- **Before first use:** an intro panel. "I'm an AI assistant. I can explain online abuse, help you stay safe, and point you to support. I'm not a lawyer or the police, and I can make mistakes. Don't share names, phone numbers or addresses. If you're in danger now, call 991 (police)." The dismissal is remembered in sessionStorage.
- **UI:**
  - Message list and composer (2000-character counter).
  - Starter chips from 14.2.
  - Streamed answer, then **Sources** chips (link to P-03/P-06/P-08) and **Suggested pages**.
  - "Start over" clears the history, which is held in memory only.
- **Emergency mode** (`meta.mode=emergency`): the answer area shows the `EmergencyCard` (full) at the top with the fixed message. The composer stays available.
- **Error / fallback:** "The assistant is unavailable. Here are pages that may help:", listing `fallback` passages as links.
- **A11y:** the message list is `aria-live="polite"`. Streaming is announced at the end of a message, not per token. The composer has a label. Enter sends; Shift+Enter makes a new line.
- **Privacy:** no persistence beyond the tab. The page `<title>` is neutral ("Help — SafeVoice").

### P-08 Support and resource directory — `/support`
- **Data:** 12.7, 12.8.
- **Top:** `EmergencyCard`. Then a search box (full text) and filters: type (resource_type), service, area (Addis Ababa, nationwide, online, …) and "Emergency only".
- **Results:** `ResourceCard` list (name, type badge, description, services chips, service area, website, phone and e-mail with tap-to-call/mail, "Verified {last_verified_at} — source" link).
- **Empty:** "No matches" plus a reset button and a suggestion to contact a listed nationwide organisation.
- **Banner:** "Information is checked regularly but may change. Contact the organisation to confirm."

### P-09 Report an incident — `/report`
- **Data:** 12.10 (platforms), 3.1 (uploads), 3.2 (submit).
- **Component:** `ReportWizard` (§6.1). Before the wizard: a **"Before you start"** panel covering what happens to the report, who sees it, that the reporter can stay anonymous, how long data is kept (link to P-12), that this is **not** an emergency service (with `EmergencyCard` compact), and an "I'm in immediate danger" link that opens the full `EmergencyCard`.
- **Steps:**
  1. **What happened:** platform (select), type of abuse (cards with plain-language descriptions plus "Not sure"), incident date (date picker plus an "approximate" checkbox), "Did this happen to you?" (yes / someone else / prefer not to say).
  2. **Links:** up to 10 URLs, each with a role (content / profile) and inline validation. An info box explains how to copy a link per platform.
  3. **Description:** optional textarea (5,000 characters), with a hint not to include passwords or ID numbers.
  4. **Evidence files:** drag-and-drop or tap-to-select, up to 5 files of 10 MB each (JPG, PNG, WebP, PDF). Each file shows a progress bar and an "uploaded / checking" state. A tip links to the evidence-preservation guide.
  5. **Contact (optional):** name, method and value, plus a consent checkbox "You may contact me about this report". Explains that leaving it blank keeps the report anonymous.
  6. **Review and consent:** a summary of the answers, the privacy notice summary with the version (P-12 link), the mandatory consent checkbox, the danger checkbox, the anti-abuse widget (§12 decision) and the Submit button.
- **Validation:** inline per field. Errors are announced to screen readers and focus moves to the first error. The step indicator shows completed and remaining steps.
- **Local draft:** off by default. An option "Save my progress on this device" stores a draft in localStorage (excluding files and contact details), with a warning about shared devices.
- **Submit states:** submitting (button spinner, the form is locked); error 429 or 5xx (a message with a retry option; inputs preserved); success → P-10.
- **Mobile:** one question group per screen; large touch targets (≥ 44 px); the file picker opens the camera roll.

### P-10 Report submitted — `/report/submitted`
- **Data:** in-memory state from the submission response only. Refreshing the page shows a generic message, because the tracking code cannot be retrieved again.
- **Content:** `TrackingCodeCard` (reference + tracking code), "What happens next" (timeline: received → a trained reviewer looks at it → may ask for more info through tracking → closed), support resources, and an evidence-preservation tip.
- **If `danger_guidance`:** the `EmergencyCard` is shown first.

### P-11 Track a report — `/track`
- **Data:** 3.3, 3.4, 3.5. A form with the reference and tracking code (both with paste support and auto-formatting of dashes).
- **Result card:** status (one of the four with a friendly label), submitted date, last updated, generic message.
- **If an info request is open:** its message, a reply textarea (3,000 characters), optional file uploads (3) and Send.
- **"Delete my report":** choose a scope (contact details only / entire submission), confirm in a dialog that explains the consequences → 3.5.
- **Errors:** wrong codes → "We couldn't find a report with these details" (never "wrong code"); 429 → "Too many attempts, try again later".
- **Session:** the codes are not kept after leaving the page; a "Close" button clears the state.

### P-12 Privacy notice — `/privacy`
- Versioned content (`privacy_notice_version`, e.g. `2026-12-v1`) with a plain-language summary first, then the full notice.
- **Content:** controller (per D-02), what is collected and why, who can see it, retention (doc 12 §7), the reporter's rights and how to exercise them (tracking page deletion), AI processing and any third-party processors (LLM provider, if enabled), cross-border transfer statement, contact.
- Previous versions are listed and linkable.

### P-13 About / how it works — `/about`
- Mission, who runs it (D-02), how reports are reviewed, **how the AI works and its limits** (evaluated languages and metrics from 7.4, model-info published as static text at release), the case-study selection method, the demo-mode disclosure ("The demonstration environment uses clearly labelled synthetic data"), the tamper-evident (not tamper-proof) integrity statement for the hackathon (doc 10 §5), and contact.

---

## 5. Restricted pages

Common to all restricted pages:

- Layout `AppShell`: sidebar, top bar, `DemoBanner` (when any demo data is visible, or the environment is a demo), and a session timeout warning dialog at 25 minutes idle (idle limit 30 min, doc 12 §5).
- Data fetching: TanStack Query with the generated client (BE-13); lists use server pagination.
- Every list has loading (table skeleton), empty (an explanation and a primary action), error (message, `request_id`, retry) and permission-denied ("You don't have access to this", with no hint about whether the item exists) states.
- `next/headers` sets `Cache-Control: no-store`; pages are not prerendered.

### P-R01 Login — `/login`
- Email and password (1.1), with no "remember me". Errors are generic; lockout shows "Too many attempts — try again in 15 minutes or contact an admin".
- **Invitation acceptance** is a sibling route `/invite/[token]`: set a password with a strength meter, plus code of conduct acceptance with the full text (1.8).

### P-R02 MFA — `/login/mfa`
- **Verify:** a 6-digit input (one-time-code autocomplete) → 1.2.
- **Enrol** (first login): a QR code and the secret in text form → confirm code (1.3, 1.4) → recovery codes shown once, with "Download .txt" and an "I've saved these" checkbox before continuing.

### P-R03 Dashboard — `/app`
- **Data:** 11.1, 11.2, 11.3.
- **Row 1 — `StatTile`s:** Submitted incidents · Collected content items · Potential abuse detections · Pending reviews (links to P-R06) · Completed reviews.
- **Row 2:** "Detections by category" (horizontal bar chart, sorted descending, AI categories labelled "AI-detected") and "Evidence outcomes" (stacked bar: relevant / rejected / incomplete / unavailable).
- **Row 3:** "Incidents and detections over time" (weekly line chart, 2 series) and "By platform" (bar).
- **Row 4:** "Recent activity" (11.2 list: time, actor, action, ref link) and "My claimed items".
- **AI–human agreement tile:** "Reviewers agreed with the AI on 78% of 91 reviewed items". This builds the habit of scepticism.
- **Chart rules:** no pie charts; a maximum of 7 colours from the status and category palette; values on hover and in an accessible data table (a "View as table" toggle); demo data is excluded unless the "Include demo data" toggle is on, and is marked when included.

### P-R04 Incidents — `/app/incidents`
- **Data:** 4.1. Filter bar: status, platform, abuse type, date range (created/incident), assigned (me / unassigned / anyone), priority, danger flag, include demo.
- **Table columns:** Reference · Status · Priority (danger icon) · Platform · Reported type (tag "Allegation") · Incident date · Evidence count · Assigned · Created.
- **Actions:** "New internal incident" (4.2 dialog). Sorting via the column headers. Saved filters in the URL.

### P-R05 Incident detail — `/app/incidents/[ref]`
- **Data:** 4.3, 4.4, 4.5, 4.6, 9.5/9.6, 4.7.
- **Header:** reference, status pill, priority, assignee (select), actions: Change status, Request info, Close (needs a reason), Generate report (→ P-R09 wizard prefilled).
- **Tabs:**
  1. **Report:** reporter's account under an `AssertionTypeTag` "Allegation" — platform, type, date, `reporter_is_target`, description. Contact details are hidden behind a "Reveal contact" button (audited) and shown only if `contact_consent`.
  2. **Links:** each URL with platform, collection status, the linked content item, and a "Collect" action. "Add link" with auto-collect.
  3. **Files:** thumbnail grid of sanitised derivatives, with hash and scan status. Clicking opens a viewer (no inline PDF; PDFs show "Download to view", doc 12 §6). A "Download original" button requires `evidence.export`.
  4. **Evidence:** a list of linked evidence records (status, category, account), plus "Create evidence from content item".
  5. **Notes:** a timeline with `AssertionTypeTag`s and an "Add note" form.
  6. **Info requests:** a list and a form with a warning callout: "The reporter-facing message is visible to anyone with the tracking code. Do not include names, links or case details."
- **Danger flag banner** at the top when set, with a reminder of the escalation procedure.

### P-R06 Review queue — `/app/review`
- **Data:** 8.1, 8.12 (bulk promote), 8.5.
- **Default view:** statuses NEWLY_DETECTED, PENDING_REVIEW, UNDER_REVIEW. Filters as in 8.1. Quick toggles: "Unclaimed", "Mine", "Models disagree", "Manual captures".
- **Table:** EV ref · Status · Source mode badge · Platform · AI category (grey tag "AI") · Score · Agree icon · Excerpt (≤ 140 chars, behind a blur by default with a "Show text" toggle per session, to reduce exposure fatigue) · Account handle · Published · Collected · Claimed by.
- **Bulk:** select → "Move to pending review" (8.12).
- **Keyboard:** `j/k` to move, `Enter` to open, `c` to claim.

### P-R07 Evidence detail — `/app/evidence/[ref]`
The core screen. **Data:** 8.3, 8.5–8.9, 6.1–6.3, 7.3, 9.1–9.4.

- **Sticky header:** EV ref · `EvidenceStatusPill` · `SourceModeBadge` · incident link (or "Link to incident" select → 8.4) · claim state with Claim/Release buttons · "Verify integrity" · `DemoBanner` if demo.
- **Layout (lg+):** left column 60%, right column 40%. Stacked on smaller screens in this order.

**Left column, top to bottom:**
1. **Original material** (header label "Original material — captured {captured_at}").
   - `ContentBlock` with the verbatim text in its original script, `lang` set from `language_detected`, and parent context (video title or parent comment) collapsed.
   - "Open original source" button (6.3), opened with `rel="noopener noreferrer"`.
   - If purged: the notice from doc 10 §6.4.
   - If the record is `API_LIVE` with no screenshot: the **"Capture a screenshot now"** prompt (doc 10 §6.1).
2. **Files:** `EvidenceFileGrid` with upload (8.7) and each file's `HashDisplay`.
3. **Snapshots:** timeline of versions (captured_at, text_changed, purged), each with a `HashDisplay`.
4. **Notes:** a timeline grouped or filterable by assertion type, and an Add note form (assertion type select, with ESTABLISHED_FACT requiring a basis and showing an extra confirmation for identity-type facts; doc 12 §3).

**Right column:**
1. **`AccountPanel`** (6.4 summary, "View account" → P-R16).
2. **`AIDetectionPanel`**, **collapsed by default until the reviewer has expanded Original material** (anchoring mitigation). Contains the mandatory label, category, score, context flags, highlighted indicators, explanation, limitations, and the models with the agreement flag.
3. **`ReviewForm`** (enabled only when claimed by the current user), with the checklist from doc 10 §13.
4. **Integrity:** manifest hash, last verification result, and a "View manifest" drawer (8.8, raw JSON).
5. **Status history:** compact list.

- **States:** claim conflict 409 → a toast saying "Claimed by {name}" and the page becomes read-only; integrity FAIL → a red banner, and report generation is disabled.

### P-R08 Collection — `/app/collection`
- **Data:** 5.1–5.7.
- **Tab 1, New collection:** a URL input with live `resolve-url` (5.7), which shows the platform and support status. Then the job type (Collect this item / Scan this video's comments with a max-comments slider and an estimated quota-units display), the incident link and "Classify automatically". An unsupported platform shows "Use manual capture" and switches tabs with the URL prefilled.
- **Tab 2, Manual capture:** `ManualCaptureForm` (§6.2).
- **Tab 3, Jobs:** a table (type, target, status with a progress indicator, items collected and flagged, units, started, finished, errors). Rows link to the review queue filtered by job.
- **Quota widget:** YouTube units used today out of budget, with the reset time; X spend this month (or "disabled").
- **Demo:** a "Load demonstration data" button, visible only when `demo_mode_visible`, with a confirmation explaining that the data is synthetic.

### P-R09 Reports — `/app/reports`
- **Data:** 10.1–10.5.
- **List:** RPT ref, incident, items, status, generated by, date, SHA-256 (`HashDisplay`), Download (10.4).
- **"Generate report" wizard:**
  1. Choose the incident.
  2. Select evidence (only reviewed statuses can be selected; the others are disabled with a reason).
  3. Options (screenshots, AI analysis, notes, include rejected, redact contact, locale).
  4. Confirm. The report is then queued and the list polls until it is ready.
- **"Verify a report" panel:** drop a PDF or paste a hash → 10.5 result.

### P-R10 Audit log — `/app/admin/audit` (permission `audit.read`)
- Filters: actor, action, target type and ID, date. The table shows time, actor, action, target link, IP hash (truncated) and entry hash.
- A "Verify chain" button (15.2) shows the result with the number checked and the first break.
- Exporting the audit view as CSV is a SHOULD.

### P-R11 Settings and jobs — `/app/admin/settings` (`settings.manage`)
- Feature flags from 15.3 as typed form controls with descriptions. Changing `llm_enabled_restricted` shows a warning about the cross-border transfer and D-05.
- Job monitor (15.7) with retry for failed jobs.
- "Re-index knowledge base" (15.8).

### P-R12 Users — `/app/admin/users` (`user.manage`)
- List (2.1) and an invite dialog (2.2) that shows the invitation URL once, with copy.
- User detail drawer: roles (2.5), deactivate (2.4), revoke sessions (2.6), reset MFA with a reason (2.7), recent audit events.

### P-R13 Roles — `/app/admin/roles` (`role.manage`)
- Role list and a permission matrix editor (checkbox grid of README §3.3 keys grouped by area). System roles cannot be deleted. Guardrail: the platform warns when a non-admin role is given `user.manage`, `role.manage` or `audit.read`.

### P-R14 CMS — `/app/admin/content` (`cms.manage` / `case_study.manage` / `resource.manage`)
- Tabs: Topics, Guides, Case studies, Resources. Each list shows status, locale, last reviewed and an edit action.
- Editor (`ContentEditor`): structured fields matching the 06 §5 schema. Markdown text areas with a preview; the topic editor has 9 fixed sections; the case-study editor has a sources sub-table and a fact-check status; the resource editor has verification fields.
- "Publish" runs server validation (13) and highlights the missing fields. "Preview as public" renders through the public components.

### P-R15 Deletion requests — `/app/admin/deletion-requests` (`retention.manage`)
- List (15.4) and a decision dialog (15.5) with the legal-hold option and a reason. The dialog shows what will be deleted vs kept (doc 12 §7).

### P-R16 Account panel — `/app/accounts/[id]` (`account.read`)
- **Data:** 6.4, 6.5. `AccountPanel` in full, plus a table of collected content by this account (excerpts blurred by default, status and category) and the evidence records linked to it.
- **Explicitly absent:** a "risk score", follower graphs, cross-platform matching, a photo gallery, or any "real identity" field.
- A permanent caption: "This page lists public content collected by this platform from one platform account. It does not identify a person."

---

## 6. Component library

`components/ui` holds the shadcn primitives (Button, Input, Select, Dialog, Sheet, Tabs, Table, Toast, Tooltip, Badge, Skeleton, Checkbox, RadioGroup, Textarea, Progress).

### 6.1 Public components

| Component | Props | Behaviour / rules |
|-----------|-------|-------------------|
| `QuickExitButton` | `href = "https://www.google.com/search?q=weather"` (configurable neutral URL) | Visible fixed in the header on every public page. Clicking it **or pressing `Esc` twice within 1 s** runs `window.location.replace(href)`, so the current page is not kept in back-navigation for this tab, and clears sessionStorage. A tooltip explains that it does not erase browser history and links to a P-13 anchor with tips. On P-09 it shows a confirm-free exit, and form state is lost by design |
| `ContentWarning` | `title`, `body`, `children` | Renders a warning box with "Show content" and "Go back". Children render only after consent. The choice is remembered per page for the session |
| `EmergencyCard` | `variant: compact \| full`, `resources[]` | Static fallback content (police 991, per the UK FCDO survivor guidance in README §5) plus `is_emergency` resources from the API when available. Tap-to-call links. Full variant: "If you are in immediate danger…" with 2–3 steps. **Text is pre-approved and lives in i18n files, not generated** |
| `ResourceCard` | `resource` | Name, type badge, description, services, area, contacts (tel:/mailto:), website (external link icon, `rel="noopener noreferrer"`), "Verified on {date}" with the source link |
| `CaseStudyCard` | `case` | Title, region label, case-kind badge, TFGBV type chips, content-warning icon; the whole card is a link |
| `TopicCard`, `GuideCard` | | Card links |
| `StatCard` | `value, label, source_title, source_url, year` | Source always visible beneath the value |
| `ReportWizard` | — | Step machine (6 steps, §4 P-09). Holds state in React state only, with an optional opt-in local draft. Calls 3.1 per file and 3.2 on submit, with an `Idempotency-Key` generated once per wizard session |
| `FileDropzone` | `maxFiles, maxSizeMB, accept` | Client-side type and size checks (UX only; the server is authoritative), progress, retry and remove. Previews images through `URL.createObjectURL` and does not show PDFs inline |
| `TrackingCodeCard` | `reference, trackingCode` | Shows both in monospace with Copy buttons and a "Download as text file" option (writes `reference + code` only). A warning in bold: "Save this code now. We cannot show it again or recover it. Anyone with this code can see your report's status." A checkbox "I have saved my code" must be ticked before navigating away (a `beforeunload` prompt until then) |
| `AssistantChat`, `AssistantLauncher` | `locale` | SSE client using `fetch` + a ReadableStream parser, an abort button, citation chips, emergency-mode rendering |
| `LanguageSwitcher` | | EN / አማርኛ; keeps the path; sets the `NEXT_LOCALE` cookie |
| `StepList` | `steps[]` | Numbered steps with an optional local-only checkbox |

### 6.2 Restricted components

| Component | Props | Behaviour / rules |
|-----------|-------|-------------------|
| `AppShell` | `user, permissions` | Sidebar items filtered by permission; idle timeout dialog |
| `DemoBanner` | `visible` | Full-width red bar: "DEMONSTRATION DATA — not real". It cannot be dismissed while demo data is on screen. All demo rows also carry a `SourceModeBadge` of `DEMO` |
| `SourceModeBadge` | `mode: API_LIVE \| MANUAL_CAPTURE \| REPORTER_SUBMITTED \| DEMO` | Labels from README §3.4 exactly; icon + text |
| `EvidenceStatusPill` | `status` | The colour and label from §2.2 plus an icon |
| `IncidentStatusPill` | `status` | RECEIVED / IN_REVIEW / AWAITING_INFORMATION / CLOSED |
| `AssertionTypeTag` | `type` | ALLEGATION (amber, "Allegation"), AI_DETECTION (grey, "AI detection"), HUMAN_OBSERVATION (blue, "Reviewer observation"), ESTABLISHED_FACT (green, "Established fact"); tooltip definitions from doc 10 §10 |
| `AIDetectionPanel` | `classification, defaultCollapsed` | **Always renders the fixed label** "AI detection — requires human review. Not a finding of wrongdoing." from the API `label` field, falling back to an i18n constant when missing. Shows "Model score (not a probability)", context flags, limitations, models and agreement, and indicators highlighted inside a quoted copy of the text (never inside the original-material block). Grey styling only |
| `AccountPanel` | `account, compact` | Fields from 6.4 with "Not available from source" for nulls. The caption "This identifies a platform account, not a person." is **always rendered**. There are no aggregate scores, rankings or "number of victims". Profile links open with `noopener noreferrer`, and a tooltip suggests the logged-out browser profile (doc 10 §13) |
| `ContentBlock` | `text, lang, purged` | Verbatim text with whitespace preserved; `dir="auto"`; Ethiopic font when needed; a copy button; never truncated in detail view |
| `HashDisplay` | `value, label` | Shows the first 12 and last 4 characters (`9f2c4e1a7b3d…e0a1`) in monospace, with a copy-full button, a tooltip with the full value, and an `aria-label` that reads the label, not the hex |
| `EvidenceFileGrid` | `files, canUpload` | Thumbnails of the sanitised derivatives, scan-status badge, hash, uploader and time; PDFs as download-only tiles |
| `ReviewForm` | `evidence, onSubmit` | Decision (radio, 4 options) → conditional fields: reviewer category, agrees with AI, source state observed, rationale (min 20 characters, counter), checklist (doc 10 §13; items 1–5 required), attestation checkbox with the full text. `INCOMPLETE` reveals the info-request fields. Client validation mirrors 9.1; server errors map to fields |
| `NoteComposer` | `target` | Assertion type select. `ESTABLISHED_FACT` requires a basis, and shows an extra confirmation if the note text matches identity patterns (e.g. "is the real", "belongs to", "owned by") |
| `ManualCaptureForm` | `prefillUrl` | Platform, content URL, kind, verbatim transcription (with the instruction "type exactly as shown, including spelling and emoji; do not translate"), author fields (each optional), published-at (exact or as displayed), when you saw it, screenshots (≥ 1 required), incident, classify toggle → 5.5. The resulting badge is "Manual capture — not API-verified" |
| `CollectionJobRow` | `job` | Polls 5.3 every 3 s while QUEUED or RUNNING |
| `StatTile`, `ChartCard` | | Built on Recharts with the restricted palette; each chart has a "View as table" toggle |
| `ReportWizard` (restricted) | `incident` | §5 P-R09 |
| `PermissionGate` | `permission` | Renders children only when allowed. The API enforces permissions anyway |
| `ContentEditor` | `type` | CMS forms per content type |

### 6.3 Shared

`Logo`, `PageHeader`, `EmptyState` (icon, title, body, action), `ErrorState` (message, request ID, retry), `LoadingSkeleton`, `ConfirmDialog`, `Toast`, `DateTime` (UTC/EAT/Ethiopian calendar rendering, §8.4), `ExternalLink` (adds `noopener noreferrer` and an icon, and announces "opens in new tab").

---

## 7. Accessibility requirements (all pages; FE-17, TST-05)

- **Standard:** WCAG 2.2 AA.
- **Keyboard:** everything is reachable with a visible focus ring; there is a skip link; dialogs trap focus and restore it on close.
- **Semantics:** landmarks, one `h1` per page, form labels, `aria-describedby` for errors, and `aria-live` for async status (upload progress, job status, assistant).
- **Language:** `<html lang>` matches the locale. Inline Ethiopic within English text gets `lang="am"`.
- **Motion:** respect `prefers-reduced-motion`; no auto-playing media.
- **Targets:** at least 44×44 px on touch.
- **Text:** must survive 200% zoom and 320 px width with no horizontal scroll (except data tables, which scroll inside their container).
- **Screen-reader checks:** NVDA + Firefox and VoiceOver + Safari on P-09, P-11 and P-R07 before the demo.

---

## 8. Internationalisation

### 8.1 UI strings
- `next-intl` with message catalogues `messages/en.json` and `messages/am.json`. Keys are namespaced by page or component (e.g. `report.step1.platform.label`).
- Locale routing: the locale is stored in the `NEXT_LOCALE` cookie and does not appear in URL prefixes, which keeps routes stable for the API and analytics. `Accept-Language` is the first-visit default, and the switcher overrides it.
- **D-07:** English is complete at launch. Amharic UI strings are complete for all public pages if a native-speaker reviewer signs them off; otherwise the switcher is hidden. The restricted app is **English only** in the MVP, but content in any language is displayed correctly.
- Safety-critical strings (`EmergencyCard`, QuickExit, consent, the tracking warning, the AI label, the account caption) are flagged `"critical": true` in a side file. CI fails if a critical key is missing in any enabled locale.

### 8.2 Content locale fallback
- Content tables carry `locale` + `translation_group_id` (06 §5).
- Resolution: requested locale → `en`. When falling back, the page shows a small notice: "This page is not yet available in አማርኛ; showing English."
- Machine-translated content is **not** published for safety-critical pages without human review.

### 8.3 Ethiopic font loading
- `next/font/local` (self-hosted, no Google Fonts call from the client, for privacy and low bandwidth) with Noto Sans Ethiopic **subset** to the Ethiopic block (U+1200–U+139F, U+2D80–U+2DDF) and `font-display: swap`.
- The font is loaded on `am` pages, and on restricted pages lazily, when `ContentBlock` detects Ethiopic code points.
- The size and line-height adjustment from §2.3 is applied with `:lang(am)`.

### 8.4 Dates, numbers, calendar
- Dates are formatted with `Intl.DateTimeFormat`. Public pages show the local date (EAT, UTC+3). Restricted pages show **UTC and EAT** for evidence timestamps (`DateTime` component with a tooltip), matching the PDF (doc 10 §8).
- Numbers use the locale format. Statistics always show the source year.
- **Ethiopian calendar (SHOULD):** on `am` public pages and on the incident date picker, show the Ethiopian calendar date alongside the Gregorian date (e.g. "2026-12-04 (ኅዳር 25, 2019 ዓ.ም.)"). Conversion uses a tested library or a small, unit-tested algorithm. Storage and the API always use Gregorian ISO dates.
- Directionality: all supported scripts are LTR; `dir="auto"` on user content is a safeguard.

---

## 9. Low-bandwidth and device rules

- **Budgets:** the public home page is ≤ 200 KB of JavaScript (gzip) and ≤ 500 KB total on first load. The LCP target is under 2.5 s on throttled "Fast 3G" (doc 04).
- Server components by default; client components only where interactivity is needed (wizard, assistant, filters).
- Images: AVIF/WebP via `next/image`, lazy-loaded, sized; illustrations as SVG.
- No third-party scripts on public pages (no chat widgets, analytics SDKs or social embeds). This is also the privacy rule.
- Assistant: streaming reduces the perceived latency. A "Low data mode" (SHOULD) disables streaming and shows the answer when complete.
- Report form uploads: show the file size, allow removal, and compress images client-side (optional, ≤ 2560 px) **only if the user opts in**, because compression changes the hash of the evidence file. By default the original file is uploaded.
- Offline: public guides are cached through a service worker (SHOULD) so that safety steps are readable without a connection.
- Works on Android Chrome 2–3 versions back, iOS Safari 16+, and desktop evergreen browsers.

---

## 10. Copy rules (both environments)

- Use "people who experience online abuse" and "survivor" (also "target" in technical contexts). Never "victim" as an identity label in UI copy, unless quoting a source.
- Restricted: "account associated with the content", never "offender" or "perpetrator" (doc 10 §11).
- Error messages say what happened and what to do next, without blame ("We couldn't upload this file. It may be larger than 10 MB.").
- Keep it short. Public paragraphs are at most 4 sentences.

---

## 11. Page ↔ requirement ↔ task traceability

| Page | Module | API | Task |
|------|--------|-----|------|
| P-01 | A | 12.9 | FE-02 |
| P-02, P-03 | B | 12.1, 12.2 | FE-03 |
| P-04, P-05 | C | 12.5, 12.6 | FE-04 |
| P-06 | D | 12.3, 12.4 | FE-05 |
| P-07 | F | 14.1, 14.2 | FE-06, AI-10 |
| P-08 | E | 12.7, 12.8 | FE-07 |
| P-09, P-10, P-11 | G | 3.1–3.5, 12.10 | FE-08, FE-09 |
| P-12, P-13 | A/G | static CMS | FE-02, SEC-07 |
| P-R01, P-R02 | U | 1.1–1.8 | AU-01…AU-03, FE-10 |
| P-R03 | P | 11.1–11.3 | FE-10 |
| P-R04, P-R05 | P, M | 4.x, 9.5–9.6 | FE-11 |
| P-R06 | M | 8.1, 8.12 | FE-12 |
| P-R07 | I, J, K, L, M | 6.x, 7.3, 8.x, 9.x | FE-13 |
| P-R08 | H, I | 5.x | FE-14 |
| P-R09 | N | 10.x | FE-14 |
| P-R10…P-R15 | U | 2.x, 13, 15.x | FE-15, FE-16 |
| P-R16 | K | 6.4–6.6 | FE-13 |


---

## 13. Final Visual Brand Identity & Live Capture UI (Supersedes §2.1–2.2 & adds P-R17)

### 13.1 Approved Brand Palette (Warm Oxblood Burgundy + Peach Cream + Terracotta)

- **Primary (Default) Palette:**
  - Deep Oxblood (`--brand-burgundy`): `#59171B` (dark anchor, primary actions, headers)
  - Warm Peach Cream (`--brand-peach`): `#FED7B8` (light accent, outer circles, soft highlights)
  - Mid-tone Terracotta (`--brand-terracotta`): `#A95A4B` / smooth gradient transition between `#59171B` and `#FED7B8`
  - Warm neutral surfaces (`#FBF7F3`, `#FFFFFF`) and dark ink (`#200508`, `#3B1A1D`) for WCAG AA contrast.
- **Dark Palette:**
  - Abyssal Espresso (`--brand-dark-espresso`): `#200508`
  - Dusty Rose (`--brand-dark-rose`): `#8C484E`
  - Deep Wine / Plum Brown: smooth gradient transition between `#200508` and `#8C484E`.
- **Gradient Direction:**
  - Outer bars: dark at top (`#59171B` / `#200508`), transitioning smoothly to lighter tone at bottom (`#FED7B8` / `#8C484E`).
  - Center bar: lighter at top, transitioning smoothly to darker tone at bottom.
  - Outer circles: corresponding light accent color (`#FED7B8` / `#8C484E`).
- **Logo & Favicon:** Original illustrated woman's face SVG mark in burgundy, peach-cream, and gradient details (primary with wordmark, compact sidebar, icon-only, light-background, dark-background, and simplified matching favicon).

### 13.2 Live Capture Studio (`P-R17` — `/app/capture`)

- **States:** `READY`, `REQUESTING_PERMISSION`, `RECORDING`, `PAUSED`, `UPLOADING`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED`.
- **Controls:** Start Live Capture (with explicit authorization checkbox), Pause, Resume, Stop, Bookmark Moment, Recording Duration timer, Capture Source Type badge, Upload Progress, Processing Progress, Connection Status, and Persistent Unmistakable Recording Indicator.
- **Review Integration:** Playback of original recording, timeline markers for bookmarks and extracted frames, side-by-side OCR transcript with uncertainty badges and editable human-review layer, and "Analyze Selected with AI" action.
- **Fallback:** Browser compatibility check with automatic guidance to the existing Manual Upload fallback when `getDisplayMedia` is unavailable.
