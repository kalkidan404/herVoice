# Document 17 — Project Roadmap and Hackathon Execution Plan

> Related: [01 PRD](01-product-requirements-document.md) · [05 Architecture](05-system-architecture.md) · [13 Development tasks](13-development-task-breakdown.md) · [14 MVP](14-mvp-scope-and-prioritization.md) · [15 Antigravity](15-antigravity-implementation-instructions.md) · [16 Testing & deployment](16-testing-and-deployment-plan.md)

## 0. Planning assumptions

The project brief does not specify a fixed event schedule. This roadmap uses a **72-hour build window**, with a **48-hour compression variant**. Phase 0 preparation occurs before the clock starts.

| Assumption | Baseline |
|---|---|
| Build window | 72 hours |
| Compressed window | 48 hours |
| Team | 4–5 people |
| Code production | Google Antigravity with human task owners/reviewers |
| Data | Synthetic/demo only |
| MVP collection | YouTube official API plus manual capture and fixtures |
| Optional features | X connector, restricted-data LLM and external archive remain disabled unless approved |

This is a planning baseline, not a promise that every SHOULD feature will be completed. The MUST list in doc 14 and acceptance criteria in doc 13 determine completion.

## 1. Product delivery strategy

Build one complete, safe vertical slice before expanding horizontally. The central demonstration is:

1. A public visitor understands the platform's purpose and safeguards.
2. A reporter submits a synthetic incident and receives a one-time tracking code.
3. An authorized investigator signs in with MFA.
4. The investigator creates a scoped collection job for a public YouTube test video or uses clearly labelled fixtures.
5. The system extracts only returned fields and records missing fields.
6. The AI provides a contextual triage signal with limitations.
7. A human reviewer records a decision, rationale and attestation.
8. The system preserves a snapshot, hashes and chain-of-custody data.
9. A PDF evidence report is generated and integrity-verified.

The public awareness site is the second essential pillar and should be usable even if a live external connector fails.

## 2. Phase 0 — Pre-hackathon preparation

**Complete before T+0.** Do not spend the build window discovering credentials, content sources or team responsibilities.

### 2.1 Product and governance preparation

- Confirm the product name, purpose statement and non-goals from doc 01.
- Confirm that demo data is synthetic and no real survivor report will be processed.
- Assign one owner for security/privacy decisions and one for final go/no-go.
- Prepare the unresolved decision register: D-02, D-03, D-05, D-06, D-08, D-09, D-10 and D-11.
- Obtain team agreement on the no-deanonymisation and lawful-collection rules in doc 09 and doc 12.

### 2.2 API and test preparation

- Create a team-controlled YouTube test video with comments that the team is authorized to use.
- Confirm a YouTube Data API project/key and a conservative quota budget.
- Record a sanitized sample of actual API responses for video, channel and comment resources.
- Verify that the chosen test video has comments enabled.
- Prepare synthetic incident reports, synthetic account examples and safe fixture content.
- Prepare a fallback fixture path in case network access, API quota or provider availability fails.
- Do not create or request X API credentials unless D-06 is approved.

### 2.3 Content preparation

- Prepare 10 education topic seeds and 10 safety guide seeds.
- Prepare 4–6 candidate case studies using published, sourced material only.
- Mark research-pattern content distinctly from documented individual cases.
- Verify support directory entries and emergency contact details from authoritative sources.
- Prepare visible sources for all homepage statistics.
- Have a reviewer check trauma-informed language and avoid unnecessary graphic detail.

### 2.4 Technical preparation

- Create repository and protect `main`.
- Install Docker, Python, Node, Git and Antigravity.
- Add `.gitignore`, `.env.example`, `AGENTS.md` and CI skeleton.
- Test PostgreSQL with pgvector, S3-compatible storage and ClamAV locally.
- Confirm team members can clone, run and test the skeleton.
- Create issue/task board from doc 13.
- Agree branch naming, PR review and integration owner.

**Phase 0 exit gate:** team-controlled test source and fixtures exist; repository runs locally; task owners are assigned; no real data is present; open governance decisions are visible.

## 3. 72-hour build schedule

### Phase 1 — Foundation and public credibility (T+0 to T+12)

| Time | Work | Owners | Exit evidence |
|---|---|---|---|
| T+0–2 | Repository, Compose, CI, environment validation | Backend/DevOps | Services healthy; secret scan passes |
| T+2–5 | DB migrations, RBAC seeds, base API and frontend shell | Backend + frontend | API health, DB migration, app shell |
| T+5–8 | Home, education, case, guide and resource pages | Frontend + content | Public pages render from published seed data |
| T+8–10 | Public content API and source validation | Backend + content | Published-only filtering and visible sources |
| T+10–12 | Accessibility and mobile pass | Frontend | Keyboard smoke and responsive review |

**Gate 1:** the public site is credible and usable. If behind, cut animation and visual polish before cutting sources, accessibility or privacy controls.

### Phase 2 — Secure access and report intake (T+12 to T+28)

| Time | Work | Owners | Exit evidence |
|---|---|---|---|
| T+12–16 | Login, session handling, MFA and RBAC | Backend/security | Auth and permission tests pass |
| T+16–20 | Report submission, tracking secret, consent | Backend + frontend | Synthetic report E2E |
| T+20–24 | Upload quarantine, validation and malware scan | Backend/DevOps | Safe upload test; scanner failure remains quarantined |
| T+24–28 | Restricted dashboard and incident detail | Frontend + backend | Authorized staff can view synthetic incident |

**Gate 2:** no restricted page or API can be accessed without authentication, MFA and permission. Tracking reveals only coarse status.

### Phase 3 — Collection, evidence and review (T+28 to T+50)

| Time | Work | Owners | Exit evidence |
|---|---|---|---|
| T+28–32 | Connector interface, YouTube API connector and fixtures | OSINT/backend | Video/comment collection succeeds or fixture fallback works |
| T+32–36 | Normalization, missing fields and account panel | OSINT/backend + frontend | No fabricated fields; account ≠ person label |
| T+36–40 | Canonical snapshots, SHA-256, manifest and status history | Evidence/backend | Integrity test passes |
| T+40–44 | Review queue, claim/release, decision and notes | Frontend + backend | Human decision recorded with rationale |
| T+44–47 | 30-day refresh/purge and unavailable-source states | OSINT/backend | Simulated refresh/purge tests pass |
| T+47–50 | End-to-end integration and defect fixes | All | Seven-step workflow reaches review state |

**Gate 3:** source, AI and human review are visibly separate. No AI output changes evidence status.

### Phase 4 — AI, reports and demo hardening (T+50 to T+72)

| Time | Work | Owners | Exit evidence |
|---|---|---|---|
| T+50–55 | Encoder baseline, taxonomy, context flags and fusion | AI/ML | Reproducible classification output |
| T+55–59 | Public RAG assistant and fixed emergency mode | AI/ML + frontend | Citation and emergency tests pass |
| T+59–63 | PDF evidence report, watermark and verification | Evidence/backend + frontend | PDF generated and hash verified |
| T+63–66 | Security, accessibility and API contract regression | Security + all | Required suites green |
| T+66–69 | Full demo rehearsal and fallback path | All | Timed demo succeeds twice |
| T+69–72 | Freeze, backup/restore check, presentation prep | Lead + all | Go/no-go checklist signed |

## 4. 48-hour compression variant

The 48-hour variant is a controlled reduction, not a reason to weaken safeguards.

| Window | Focus | Required outcome |
|---|---|---|
| T+0–6 | Foundation + minimal public pages | Running app, database, sourced home/education content |
| T+6–14 | Auth/MFA/RBAC + report intake | Synthetic report and safe tracking |
| T+14–28 | YouTube fixture/live path + evidence snapshots + human review | Core investigation workflow |
| T+28–38 | AI baseline + PDF report + public assistant | Advisory classification, report and citations |
| T+38–44 | Integration, security and accessibility regression | All MUST tests relevant to demo pass |
| T+44–48 | Rehearsal, backup, freeze and pitch | Stable demonstration |

If the 48-hour schedule slips, cut in this order:
1. optional visual animation and decorative effects;
2. optional filters and dashboard charts;
3. Amharic fine-tuning and nonessential localization beyond reviewed UI strings;
4. X connector, external archive and CMS editor UI (already SHOULD);
5. nonessential report styling.

Never cut MFA, RBAC, consent, safe tracking, upload scanning, evidence integrity, human review, AI disclaimers, demo separation or the fallback demo path.

## 5. Daily coordination and integration

- Start each work block with a 10-minute dependency check.
- Every task has one owner and one reviewer.
- Use short-lived branches; merge only after tests pass.
- The integration owner controls shared migrations, OpenAPI and global settings.
- Antigravity prompts must name the task ID, source documents, exact output files, acceptance criteria and tests.
- Agents must stop when requirements conflict; they must not invent a new schema or endpoint.
- Keep a visible board with `Not started`, `In progress`, `Review`, `Blocked`, `Done`.
- Reserve at least 15% of the build window for integration and defect repair.

## 6. Demo script outline (approximately 6–7 minutes)

1. **Purpose and safeguards (45 sec):** explain that the platform documents public digital traces and supports survivors; it does not identify people or publish accusations.
2. **Public value (60 sec):** show education, sourced case study, safety guide and support directory.
3. **Assistant (45 sec):** ask a general awareness question; show citations. Trigger a safety/emergency prompt and show the fixed emergency response.
4. **Report intake (45 sec):** submit a synthetic report and show one-time tracking code.
5. **Restricted access (30 sec):** sign in with demo staff account and complete MFA.
6. **Collection (60 sec):** collect a team-controlled YouTube test video or run labelled fixtures; show exact scope and missing fields.
7. **AI and human review (60 sec):** show advisory label, context flags and limitations; reviewer records a decision and rationale.
8. **Evidence/report (60 sec):** show hash/manifest verification and watermarked PDF.
9. **Limitations (30 sec):** explain that account ≠ person, AI ≠ verdict, API access is limited, and production use requires partner/legal approval.

Never use a real survivor story, a real unverified allegation or an identifiable private person in the demo.

## 7. Demo fallback plan

| Failure | Fallback |
|---|---|
| YouTube API unavailable/quota exhausted | Use sanitized recorded response fixture, visibly label it as fixture/demo data |
| Comments disabled | Use the team's prepared test video with comments enabled or fixture |
| LLM unavailable | Show encoder-only output or a labelled precomputed synthetic result |
| PDF generation fails | Show test-generated PDF from the same synthetic dataset; disclose fallback |
| Network outage | Run local Compose demo |
| Database issue | Restore from pre-demo backup; do not improvise by editing evidence records |
| Live demo account lockout | Use a separately prepared demo account with MFA and documented recovery procedure |

Fallback data must never be passed off as live collection.

## 8. Go/no-go criteria

### GO for demo only when:
- all required MUST acceptance criteria in doc 13 are met;
- the end-to-end path works from report/collection to verified report;
- demo data is synthetic and clearly labelled;
- no critical/high security defect remains;
- permissions, tracking privacy, upload safety and evidence integrity tests pass;
- AI output is clearly advisory and human review is demonstrated;
- the team can explain collection and legal limitations;
- a backup and rollback path exist.

### NO-GO when:
- real survivor data is present without approved governance;
- public routes expose restricted records;
- an account is represented as a real-world person;
- a model output is presented as proof or guilt;
- evidence hashes or audit chain fail;
- tracking can be brute-forced or reveals report existence;
- malware scanning is bypassed;
- the demo requires unauthorized platform access or scraping.

## 9. Post-hackathon roadmap

| Stage | Focus | Entry condition |
|---|---|---|
| R1 — Stabilization | Fix defects, document architecture, improve tests and CI | Demo completed |
| R2 — Governance | Confirm partner/controller, legal basis, consent, retention, disclosure and staff policy | Named operating partner |
| R3 — Security hardening | Independent security review, penetration test, key management, restore drills | Governance design approved |
| R4 — Content and language quality | Native-speaker review, Amharic evaluation, verified resources and guides | Qualified reviewers available |
| R5 — Controlled pilot | Small, supervised pilot with clear scope and incident response | All production go-live gates in doc 16 |
| R6 — Evaluation and expansion | Measure usefulness, false positives, reviewer workload and safety outcomes | Pilot review approves expansion |

No real-data pilot begins merely because the hackathon application works.

## 10. Unresolved decisions

| ID | Decision | Owner needed | Must be resolved by |
|---|---|---|---|
| D-02 | Operating partner/data controller | Project sponsor | Before real reports |
| D-03 | Real-data processing basis and consent model | Partner + counsel | Before real reports |
| D-05 | Restricted-data LLM enablement | Security/privacy lead + partner | Before any restricted LLM call |
| D-06 | X API budget/entitlement | Budget owner | Before enabling X connector |
| D-07 | Amharic content and review capacity | Native-language reviewer | Before publishing Amharic material |
| D-08 | Investigator vetting and code of conduct | Partner | Before staff access to real data |
| D-09 | Email notification policy | Privacy lead | Before email integration |
| D-10 | Eligibility for research APIs | Platform/partner contact | Before API integration |
| D-11 | Public form anti-bot approach | Security + accessibility reviewer | Before public launch |

## 11. Roadmap completion criteria

- [ ] Phase 0 preparation completed and documented.
- [ ] Team owners and reviewers assigned.
- [ ] All MUST tasks in doc 13 mapped to an owner and build window.
- [ ] 72-hour or 48-hour plan selected and scope agreed.
- [ ] Demo fallback path rehearsed.
- [ ] Go/no-go criteria reviewed by the team.
- [ ] Post-hackathon governance and production gates explicitly understood.


---

## 12. Continuous Screen Recording & Brand Identity Roadmap Alignment

- **Phase 1–3:** Include `REC-01..03` alongside core evidence preservation and AI analysis so the end-to-end demo showcases both YouTube API collection and Live Screen Recording capture.
- **Post-Hackathon (R4/R5):** Evaluate native mobile capture companion and dedicated Amharic OCR accuracy benchmarking with native-speaker reviewers.
