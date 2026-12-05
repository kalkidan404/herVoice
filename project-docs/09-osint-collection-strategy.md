# Document 9 — OSINT Collection Strategy

> Related: [01 PRD](01-product-requirements-document.md) · [03 Functional requirements](03-functional-requirements.md) · [05 Architecture](05-system-architecture.md) · [06 Database](06-database-schema-and-erd.md) · [07 API](07-api-specification.md) · [08 AI/ML](08-ai-ml-implementation-plan.md) · [10 Evidence](10-evidence-preservation-and-verification-workflow.md) · [12 Security](12-security-and-privacy-specification.md) · [14 MVP](14-mvp-scope-and-prioritization.md)

## 1. Purpose and collection boundary

The OSINT component supports a **scoped, human-initiated examination of publicly accessible content** associated with a report or a defined investigation question. It is not a general surveillance engine, keyword-wide monitoring service, identity-resolution service or automated accusation system.

Collection is limited to:
- content available through approved official APIs under their current terms and project eligibility;
- manual capture by an authorized reviewer of content they can lawfully access in an ordinary browser;
- team-owned synthetic/demo material for demonstrations and tests.

The platform must not bypass authentication, paywalls, rate limits, robots/access restrictions, CAPTCHAs or technical controls. It must not use stolen credentials, session cookies, private endpoints, hidden APIs, scraping of private groups, stealth browser automation or deceptive accounts.

## 2. Collection principles

1. **Purpose limitation:** every job has a stated purpose and bounded target.
2. **Minimum necessary:** collect only fields required for review and preservation.
3. **Source fidelity:** preserve what the API actually returned; missing values remain null.
4. **No identity inference:** identify platform accounts, not people.
5. **Human initiation:** an authorized investigator creates or approves each scope.
6. **Traceability:** record collector, connector version, collection time, request scope and source status.
7. **Platform compliance:** refresh and purge platform-derived data according to current terms and the policy in doc 10.
8. **No automated verdict:** classification supports triage only; a human reviewer decides relevance.

## 3. Approved platform matrix

| Source | MVP status | Permitted collection | Exclusions / conditions |
|---|---|---|---|
| YouTube Data API v3 | MUST | Public video, channel and comment data returned by approved API calls; one explicitly supplied video URL; max 2,000 comments per scoped MVP scan | API key and quota required; comments may be disabled, unavailable or restricted; no login scraping |
| X API v2 | SHOULD, disabled by default | Only fields available under an active approved paid/free API entitlement | Enable only after budget D-06 and terms review; no scraping fallback |
| Facebook | Manual capture only | Reviewer captures a publicly viewable page/post using ordinary browser access and records URL/time | No automated scraping, private group access, friend graph or login automation |
| Telegram | Manual capture only | Reviewer captures a public channel/post they can ordinarily view | No private group scraping or unofficial bulk extraction |
| TikTok | Manual capture only | Reviewer records publicly visible material manually where lawful | Research API eligibility must not be assumed; no automated scraping |
| Instagram | Manual capture only | Reviewer records publicly visible material manually where lawful | No automated scraping or account takeover |
| Other sources | Not enabled | Manual source reference only pending review | Requires documented legal, platform and privacy approval |

Only connectors listed in this table may be implemented. Adding a connector requires an explicit change to this document, doc 12 threat/privacy review, doc 07 API contract, doc 13 tasks and doc 16 tests.

## 4. Scope creation and validation

A collection job must specify:
- platform;
- target type (`VIDEO`, `CHANNEL`, `POST`, `COMMENT_THREAD`, `MANUAL_CAPTURE`);
- exact target URL or platform identifier;
- purpose/reason code;
- related incident reference, if applicable;
- requested scope and maximum result count;
- requesting user and timestamp.

The API validates the platform/target pair, parses and canonicalizes the URL, rejects unsupported domains and malformed IDs, checks user permission, checks feature flags and quota, then stores a durable job. The UI must show the target and scope before submission.

For YouTube MVP:
- A video URL job may fetch the video metadata and the public comment thread.
- A channel URL job may fetch channel metadata and only the bounded content explicitly selected in the request.
- A comment URL/job must resolve to the permitted parent video/thread; unsupported targets fail closed.
- A scan is limited to 2,000 comments per video for the MVP.
- Pagination tokens are stored only as operational job state and are not exposed publicly.
- A quota or comments-disabled response is recorded as a structured outcome, not treated as a system defect.

## 5. Collection workflow

```mermaid
flowchart TD
  A[Investigator chooses exact public URL] --> B[Permission and purpose check]
  B --> C[URL canonicalization and allowlist]
  C --> D[Quota and feature-flag check]
  D --> E[Create durable job]
  E --> F[Connector calls official API]
  F --> G{Provider response}
  G -->|Success| H[Store restricted raw response temporarily]
  G -->|403 / 404 / disabled| I[Record SOURCE_UNAVAILABLE]
  G -->|Quota exceeded| J[Record QUOTA_EXCEEDED]
  H --> K[Normalize allowlisted fields]
  K --> L[Persist content item + snapshot]
  L --> M[Hash canonical snapshot]
  M --> N[Queue classification if enabled]
  N --> O[Human review]
  I --> O
```

Every stage records timestamps and a bounded status. Retrying must be idempotent and must not create duplicate content items or snapshots for the same capture version.

## 6. Normalized data contract

### 6.1 Content item fields

The normalized content model is `content_items` in doc 06. Supported fields are:

| Field | Meaning | Rule |
|---|---|---|
| `platform` | Source platform | Enum from approved connector list |
| `platform_content_id` | Provider's public content identifier | Null if not returned |
| `content_type` | Video, comment, post, channel item, etc. | Controlled vocabulary |
| `canonical_url` | Public source URL | Must be canonicalized, no credentials/query secrets |
| `published_at` | Provider timestamp | Null if unavailable |
| `collected_at` | Our capture timestamp | Always set server-side |
| `language_code` | Provider/language detector result | Null if unknown; identify detector provenance |
| `text_content` | Public text returned by source or manually captured | Subject to source retention/purge rules |
| `missing_fields` | Array of fields not returned | Explicitly list material missing fields |
| `source_unavailable` | Source unavailable or no longer accessible | Boolean, with reason in job/snapshot metadata |

### 6.2 Account fields

`public_accounts` may contain only:
- platform name;
- platform-provided public account/channel ID;
- public username/handle;
- public profile URL;
- allowlisted public metadata returned by the approved API;
- metadata source and first/last-seen timestamps.

The account panel must display: **“This identifies a platform account, not a person.”**

Do not collect or infer:
- legal/real names not explicitly and lawfully supplied as part of a documented public source record;
- personal email, phone, home address or precise location;
- IP address, device IDs, login credentials or private contact information;
- follower/friend graphs for identification;
- cross-platform identity matches;
- writing-style or face-based identity attribution.

### 6.3 YouTube API response fields

The connector may normalize only fields present in the actual YouTube Data API response for the requested resource/part. The implementation must pin API `part` and field allowlists in code and include recorded, sanitized provider-response fixtures in tests.

Candidate normalized fields, where returned:
- video: `id`, `snippet.title`, `snippet.description`, `snippet.channelId`, `snippet.channelTitle`, `snippet.publishedAt`, `snippet.tags` only if requested and returned;
- channel: `id`, `snippet.title`, `snippet.description`, `snippet.customUrl`, `snippet.publishedAt`;
- comment thread/comment: `id`, `snippet.videoId`, `snippet.topLevelComment.id`, `snippet.topLevelComment.snippet.textDisplay`, `authorChannelId.value` where returned, `authorDisplayName`, `publishedAt`, `updatedAt`, `likeCount`, `totalReplyCount`.

Do not assume `authorLocation`, email, phone, IP, device data or any field not returned by the actual API response. Do not parse a display name into a real-world identity.

## 7. Manual capture workflow

Manual capture is the MVP path for platforms without an approved API connector.

1. Reviewer opens the public source through ordinary access.
2. Reviewer confirms the source is public and accessible without bypassing controls.
3. Reviewer records the canonical URL, platform, capture timestamp and reason.
4. Reviewer captures a screenshot or PDF using the approved evidence workflow.
5. Reviewer records what is visible and what is not visible; no inferred missing content.
6. Original capture is uploaded to private storage, scanned, hashed and linked to an evidence record.
7. Reviewer records whether the content was directly observed, quoted by another source or described by a third party.
8. The record is marked `MANUAL_CAPTURE`; it is never represented as an API-verified extraction.

The interface must distinguish “captured by reviewer” from “returned by platform API”.

## 8. Refresh, deletion and unavailable sources

Platform-derived data must be refreshed at least every 30 days for the MVP policy. On refresh:
- request only the same approved resource and fields;
- create a new snapshot if the source changed;
- update `last_seen_at`;
- record API errors and source availability;
- purge platform-derived text and other fields when required by platform terms or the policy in doc 10;
- retain only permitted integrity metadata, collection history and reviewer-authored notes that are independently lawful to retain.

If the provider returns 403, 404, comments disabled, deleted or inaccessible:
- set the relevant job outcome to `SOURCE_UNAVAILABLE`;
- preserve the last permitted capture's hash and the fact that it existed;
- do not claim the content remains online;
- do not reconstruct or replace purged text from memory, search snippets or another account;
- show the limitation clearly in the UI and any report.

The 30-day policy must be checked against current platform terms before any real deployment. Where platform rules require a shorter period or deletion, the stricter rule wins.

## 9. Quota, retries and failure handling

| Condition | Job result | Retry policy |
|---|---|---|
| Invalid URL/unsupported host | `FAILED` with `INVALID_TARGET` | No retry |
| User lacks permission | Request rejected | No job created |
| Feature flag disabled | `FAILED` with `CONNECTOR_DISABLED` | No automatic retry |
| API quota exhausted | `QUOTA_EXCEEDED` | Retry only after known reset/window |
| Comments disabled | `SOURCE_UNAVAILABLE` | No repeated polling |
| Provider 403 | `SOURCE_UNAVAILABLE` or `ACCESS_NOT_PERMITTED` | No retry unless operator verifies scope/entitlement |
| Provider 404 | `SOURCE_UNAVAILABLE` | No retry |
| Timeout / transient 5xx | `PARTIAL` or retryable failure | Bounded exponential backoff with jitter |
| Malformed response | `FAILED` with `PROVIDER_SCHEMA_CHANGED` | Stop; operator review required |
| Worker crash | Job lease expires | Reclaim idempotently |

Never retry in a way that multiplies quota use or hammers the provider.

## 10. Derived data and AI

AI classification is performed only on content that remains within the approved collection/retention policy. `classifications` stores versioned labels, model scores, context flags, indicators and limitations. The raw source text and excerpt indicators must be purged when the corresponding source snapshot is purged, except where a separately approved lawful basis exists.

The derived-data caveat must be visible: retaining a model label does not grant permission to retain the underlying source content indefinitely. No public or external output exposes account identifiers or AI labels.

## 11. Abuse prevention and investigator governance

- Collection requires an authenticated investigator with `collection.manage`.
- Jobs must be tied to a specific URL and purpose.
- No bulk username list, platform-wide search, keyword surveillance or continuous monitoring.
- Rate and quota limits apply per user and per platform.
- All job creation, cancellation, result access and evidence export are audited.
- Staff must accept a code of conduct and receive training on victim testimony, satire, journalism, counterspeech and contextual ambiguity.
- Misuse or targeting of critics results in suspension pending audit review.
- No public account ranking or searchable “offender” list exists.

## 12. Test fixtures and verification

Tests use recorded real provider response shapes with secrets and personal data removed, plus synthetic fixtures. Never fabricate fields to make a test pass.

Required tests:
- URL allowlist and canonicalization;
- unsupported platform and target rejection;
- user permission and feature-flag enforcement;
- YouTube response normalization with absent optional fields;
- `commentsDisabled`, 404, 403 and `quotaExceeded` mapping;
- max-2,000-comment bound;
- pagination and idempotent retry;
- duplicate content ID handling;
- raw response expiry and 30-day refresh;
- source-unavailable purge behaviour;
- account metadata allowlist and absence of identity fields;
- audit event generation;
- provider schema drift fails closed.

## 13. Open decisions

| Decision | Current status |
|---|---|
| YouTube API project/key owner and quota budget | Must be supplied in Phase 0 |
| X API entitlement and spend ceiling (D-06) | Disabled until approved |
| Manual-capture evidence retention for non-API sources | Requires controller/legal review before real data |
| Whether any additional connector is lawful/eligible | Not assumed; requires a change request |
| Partner-approved purpose codes and staff conduct process | Required before real investigations |


---

## 9. Live Screen Recording (Primary Manual Capture Workflow)

For platforms without an approved public API (Facebook, Telegram, Instagram, TikTok, or private/authorized messaging views), **Live Screen Recording** replaces static manual screenshots as the primary capture workflow, while retaining manual file uploads as a fallback:

- **Explicit User Authorization:** Initiated only by an authorized user clicking **Start Live Capture** and confirming authorization, followed by the browser's native `getDisplayMedia()` source picker.
- **No Automation / No Scraping:** No DOM scraping, no headless browser automation, no private API access, no credential collection, and no background recording after stream termination.
- **Provenance:** Recorded sessions are tagged `LIVE_SCREEN_RECORDING` (distinct from `API_LIVE` and `DEMO`).
