# 1. LostLink AI

**AI-powered multi-organization lost property and recovery management**

B.Tech major project, Computer Science and Engineering

Kartik Gupta · [Roll number] · [Department and institution]

[Supervisor and designation] · 29 December 2026

## 2. Certificate placeholder

[Institution letterhead]

[Insert approved certificate text after the supervisor verifies the work.]

[Guide signature and date] · [Department approval and seal, where required]

## 3. Declaration

Draft for the candidate to verify and sign. I take responsibility for the submitted implementation, the evidence reported here and the attribution of software, pretrained models and development assistance. I have disclosed synthetic experiments and the limits of local verification.

[Add the institution’s required AI-assistance disclosure, candidate signature and date.]

## 4. Acknowledgement

[Add the names and contributions of the guide and reviewers after obtaining permission.] This work uses the open-source projects and pretrained models listed in Section 28. Development included AI-assisted programming, testing and documentation.

## 5. Abstract

LostLink AI connects two reports of an object while keeping the decision to return it with a human reviewer. A React client serves individuals and organizations through a FastAPI service and PostgreSQL. The service evaluates text, photos, dates and places and distinguishes automatic alerts from candidates requiring review. On a synthetic set of 36 reports, all 14 paired targets appeared in the first five results. Ten of twenty alert-eligible pairs were correct. This gap illustrates why a person must check private ownership evidence before a physical handover. Testing used isolated local data.

## 6. Introduction

A library visitor may lose a navy rucksack and report it a day later. A finder at another desk may describe a blue backpack. Both descriptions can be useful, yet their words, dates and places differ. Once the desk identifies a plausible match, staff still need to establish who can collect the item and where it is stored.

## 7. Problem statement

How can independent venues find plausible pairs quickly while limiting disclosure and preventing two people from collecting the same item? A false alert consumes attention and may encourage a mistaken claim. A missed alert delays recovery. Wrongful release has a higher cost than either retrieval error.

## 8. Objectives

1. Capture consistent reports and keep private identifying details separate.
2. Rank permitted candidates with clear reasons, including missing evidence.
3. Allow organizations to control sharing and staff responsibilities.
4. Record human review, custody and physical return.
5. Measure ranking, notification errors and system reliability separately.

## 9. Existing system

This is a design comparison with common manual methods, without a field survey. A paper register can record who received an item but requires a desk visit to search it. A group message is easy to circulate but can disclose identifying details. Keyword search can overlook synonyms. None of those methods alone coordinates custody across independent locations.

## 10. Proposed system

People submit lost or found reports in an active workspace. The service compares opposite kinds of reports and exposes only permitted fields. A user can inspect possible candidates even when the system withholds an automatic alert. A separate reviewer can request more evidence, reject a claim or approve a reservation. A later handover records the return.

## 11. Feasibility study

**Technical.** The local Windows installation supports CPU inference and PostgreSQL. Pretrained weights require local disk space and cold startup time. A lightweight local mode supports installations without model weights.

**Economic.** The tested path requires no paid inference API. Hosting, email, storage, administration and verification staff would still have real costs at an institution.

**Operational.** A venue needs a designated reviewer, a way to label and store property, a process for disputed claims and a retention policy. A single staff member who found an item cannot independently approve its release.

## 12. Software and hardware requirements

Use Windows, Python 3.12, Node.js 22.12 or later, npm and PostgreSQL 18. The vector extension is optional. The browser needs JavaScript and cookies. Optional features use a camera or QR reader, a microphone, a speech service, internet map tiles and an SMTP account. Allow storage for model caches, images and backups. No minimum RAM or GPU requirement was established.

## 13. System architecture

```mermaid
flowchart TD
    B[React browser] -->|JSON and multipart| V[Vite local proxy]
    V --> A[FastAPI]
    A --> G[Session and workspace checks]
    G --> M[Reports and matching]
    G --> C[Claims and custody]
    M --> E[MiniLM and CLIP or local engine]
    M --> P[(PostgreSQL and optional pgvector)]
    C --> P
    P --> N[Notice revision check]
    N -->|SSE and polling| B
```

The browser receives an invalidation event when its latest notice ID changes. It then requests the authorized data. Database records remain authoritative across reloads.

## 14. Module descriptions

| Module | Responsibility | Principal constraint |
|---|---|---|
| Identity | Registration, login, profile and recovery | Sessions expire and can be revoked |
| Organizations | Approval, membership, roles, branches and policies | Scope comes from active membership |
| Discovery | Search, map, form and optional dictation | Guest results redact private fields |
| Matching | Local encoding, ranking and explanations | No automatic release |
| Recovery | Claims, requests for proof, QR and custody | Independent review and unique reservation |
| Governance | Complaints, moderation, suspensions and aggregates | Workspace and platform permissions differ |

## 15. Database design

Users have a home workspace and can hold multiple memberships. The membership key combines user and organization IDs. Places form a parent hierarchy. Reports store item attributes, a private clue, an optional sanitized photo and a JSON feature record. Claims reference a found report and optionally a lost report. A unique claimant and found-item pair prevents repeated claims. Partial unique indexes protect active reservations. Notices store recipient and organization separately.

Revision 004 adds verification state and purpose-bound mailbox challenges. Revision 005 adds independent suspension flags and a complaint queue keyed by report and reporter. The API checks complaint references against the current organization. Historical records survive these additive revisions.

## 16. Entity relationships

```mermaid
erDiagram
    USERS ||--o{ MEMBERSHIPS : holds
    ORGANIZATIONS ||--o{ MEMBERSHIPS : grants
    ORGANIZATIONS ||--o{ PLACES : defines
    USERS ||--o{ REPORTS : submits
    PLACES o|--o{ REPORTS : locates
    REPORTS ||--o{ CLAIMS : concerns
    USERS ||--o{ CLAIMS : requests
    REPORTS ||--o{ CUSTODY_EVENTS : tracks
    USERS ||--o{ NOTICES : receives
    USERS ||--o{ PASSPORTS : owns
    REPORTS ||--o{ COMPLAINTS : concerns
```

This logical diagram shows the primary paths. A claim can link a second report. Administrative actions also create audit events.

## 17. Use cases

```mermaid
flowchart TD
    Visitor --> Search([Search public summaries])
    Member --> Submit([Report an item])
    Member --> Inspect([Inspect candidates and claim])
    Finder --> Scan([Send a QR sighting])
    Staff --> Store([Record custody])
    Reviewer --> Decide([Review proof and record return])
    Reviewer --> Moderate([Resolve a complaint])
    Operator --> Govern([Manage platform access])
```

## 18. Data flow diagrams

**Context**

```mermaid
flowchart LR
    R[Reporter] -->|Report and evidence| L[LostLink AI]
    L -->|Ranked candidates| R
    L -->|Review queue| D[Recovery desk]
    D -->|Decision and receipt| L
```

**Report and recovery process**

```mermaid
flowchart TD
    I[Input validation] -->|Sanitized item| R[(Reports)]
    R -->|Permitted candidates| S[Score and classify]
    S -->|Eligible updates| N[(Notices)]
    S -->|Candidate IDs| C[Claim submission]
    C -->|Restricted evidence| P[(Claims)]
    P --> H[Independent reviewer]
    H -->|Approved pickup| A[(Custody and audit)]
    H -->|Decision| N
```

## 19. AI methodology

MiniLM creates a normalized 384-dimensional vector from title, category, description, brand, colour and distinctive attributes. CLIP creates a normalized 512-dimensional vector from the decoded image. Private ownership clues are excluded. PostgreSQL stores the feature arrays in JSON. With pgvector enabled, the application casts the bound vectors and computes cosine similarity with the distance operator. It does not use a persistent approximate nearest-neighbour index. NumPy supports comparisons without the extension.

## 20. Algorithms and scoring

For unit vectors, cosine similarity is their dot product. The base score is the sum of weighted similarities divided by the total available weight. Text has weight 40, photo 35, location 15 and date 10. Without a comparable image the denominator becomes 65. When available, edge layout contributes 35% of the image component. Date similarity decays exponentially with a seven-day scale. Pin distance uses a 500-metre decay scale. Without pins, a matching normalized place name in the same organization supplies location evidence.

The service then considers contradictions, sparsity, competing candidates and specific corroborating evidence. It sorts by score and breaks ties by report ID. It evaluates the top ten, with automatic alerts limited to the first five. A visually similar item alone cannot establish ownership. The displayed score is a similarity measure, never a probability of ownership.

## 21. Implementation

The frontend uses React Router and shared form components. The API validates form data with Pydantic, stores records with SQLAlchemy and controls schema revisions with Alembic. Staff record custody separately from claim decisions. Ordered report locks serialize competing reviewers. Closing a complaint leaves the report unchanged so the moderator must make an explicit moderation decision.

The dashboard attributes recoveries to the found report’s item day and root branch. Recovery percentage equals completed returns divided by found reports in that cohort. The mean interval runs from submission of the found report to recorded handover. Notifications use their own creation dates.

## 22. Testing methodology

Isolated PostgreSQL schemas exercised FastAPI and migration paths. A clean Python environment exercised SQLite fallback. Chrome drove the real web interface at 390 and 1280 pixels. Browser tests used synthetic accounts, an artificial image, local QR decoding and blocked external map tiles. A backup of the demonstration database was restored under a new name. The load test used 16 warmups and eight concurrent readers.

## 23. Actual benchmark results

| Measure | Observed |
|---|---:|
| Paired targets first | 11 / 14 |
| Precision@1 | 78.57% |
| Precision@5 | 20.00% |
| Recall@5 | 100% |
| Mean reciprocal rank | 0.893 |
| Correct / incorrect / missed alerts | 10 / 10 / 4 |
| Alert precision / recall | 50.00% / 71.43% |
| False-positive rate | 10 / 310 = 3.23% |
| Mean ranking time | 3.11 ms per query |

There was one true target per paired query. Even perfect retrieval therefore has a Precision@5 ceiling of 20%. The earlier policy produced seven correct alerts and eleven incorrect ones. This is a replay on the same synthetic labels. It cannot estimate generalization to new campuses.

The PostgreSQL run passed 65 tests. SQLite passed 58 with six skips. Seven Vitest checks passed. The local public search test returned 800 successful responses in 5.08 seconds. The median was 43.36 ms and p95 was 95.88 ms. Twelve warm measurements gave median MiniLM and CLIP times of 8.35 and 106.45 ms respectively.

## 24. Security and privacy

Argon2 protects passwords. Signed four-hour sessions require a live database record. HTTP-only strict same-site cookies and a required write header reduce exposure in the local design. Mailbox codes expire after ten minutes and have limited attempts. Public responses omit identifying evidence. A QR bearer link can be copied, so users should revoke compromised links. Keep credentials, backups, images and model files outside version control.

## 25. Limitations

The synthetic sample is small. Similar visual attributes still trigger unrelated alerts. Reversed dates, low text support and conflicting brands can withhold a genuine alert. The score loop grows with the number of eligible reports. Mail delivery and physical microphone transcription remain unverified. The local rate limiter is per process. This work does not establish production capacity, accessibility conformance or independent security certification.

## 26. Future scope

Collect consented cases with independent adjudication. Split by object and venue before tuning thresholds. Compare alert precision and reviewer effort at fixed recall. Benchmark candidate retrieval before adding vector indexes. Test assistive technology, delivery retries, centralized throttling, retention and recovery drills with an authorized operator.

## 27. Conclusion

The local implementation connects discovery, review and recorded handover. Retrieving every known target in the top five was useful, but half of the eligible alerts were wrong. That finding justifies keeping candidate retrieval separate from the decision to release property.

## 28. References

- [LostLink AI source history](https://github.com/kartik-gupta42/LostLink-AI) and the accompanying local commits.
- [Evaluation protocol and case analysis](EVALUATION.md), [Phase 3 audit](PHASE3_AUDIT.md) and [test record](../TESTING.md).
- [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [CLIP model card](https://huggingface.co/sentence-transformers/clip-ViT-B-32).
- [pgvector project](https://github.com/pgvector/pgvector), [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/) and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
