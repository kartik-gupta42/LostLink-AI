# LostLink AI

## Acceptance update · 29 December 2026

[28-section report](REPORT.md) · [Viva questions](VIVA.md) · [Demonstration](DEMO.md) · [Installation](../LOCAL_SETUP.md) · [Test record](../TESTING.md) · [Evaluation](EVALUATION.md)

The local demonstration now includes mailbox verification and recovery via configurable SMTP, grouped notices, workspace and platform suspension, complaint review, date cohorts, branch and organization summaries, report sorting and improved map failure handling. PostgreSQL passed 65 checks including live cached model inference and concurrent approvals. SQLite passed 58 with six skips. Vitest passed seven and the frontend built. The 14-target synthetic replay produced 10 correct and 10 incorrect alerts. The academic presentation is a separate editable artifact.

Before submission, complete institutional placeholders and signatures, confirm email delivery and spoken Hindi and English input, and review the remaining security and accessibility checks. Keep synthetic login details out of submission archives. Earlier results below are historical.

## Earlier submission notes

## Multi-organization lost property and recovery management

**B.Tech CSE project | Kartik Gupta | 28 December 2026**

### Abstract

LostLink connects people who lose belongings with finders and staff who can return them. A shared application supports separate venues without opening their private records to each other. It ranks likely matches, explains the evidence and keeps the decision to release an item with an independent reviewer. This report describes the local Windows build and the checks performed using synthetic records.

### Problem and design

A finder may describe the same object differently from its owner. Shared public details help people discover a match, while the distinguishing evidence needed to establish ownership must stay private. LostLink separates these tasks. The React application submits a report to FastAPI. The API validates membership and visibility, sanitizes an optional photo, stores report features in PostgreSQL and compares eligible pairs. Reviewers see proof during an authorized claim review. The custody timeline records who handled the item.

| Decision | Implementation | Limitation |
|---|---|---|
| Separate organizations | Membership checks, scoped queries and active organization status | Database operators can bypass application controls |
| Explain recommendations | Text 40, image 35, location 15 and date 10, renormalized when an image is unavailable | Ranking is uncalibrated |
| Work offline | Character features and OpenCV with pgvector or NumPy | MiniLM and CLIP need optional weights |
| Prevent double handover | Ordered row locks, independent approval and uniqueness constraints | Physical verification remains a human responsibility |
| Track custody | Random QR reference and staff-only history | A localhost link requires access to the serving machine |

### Validation

A browser walkthrough using three synthetic accounts completed reporting, matching, claim submission, intake, approval, simulated pickup and receipt verification. API tests additionally checked two independent organizations, shared discovery consent, suspended access, evidence requests and concurrent approvals. PostgreSQL passed 36 tests with one optional model skip. SQLite passed 34 with three skips. The frontend passed six tests and a production build. The two database suites overlap.

The reproducible shapes-v1 fixture pairs synthetic descriptions and generated shapes. The local combined ranker retrieved all 28 available positives within five positions, and initially generated 56 incorrect alerts out of 84. The revised local notification rule produced 20 incorrect alerts out of 48 in the same static comparison. File-order replay produced 36 incorrect alerts out of 64. All three comparisons retained 28 correct pairs. Rankings stayed unchanged. A top-five hit alone therefore does not make an alert trustworthy. The sample is too artificial to estimate real recovery rates. A later pretrained run on this same synthetic fixture retrieved 28/28 positives within five positions but produced 103 incorrect alerts out of 131. Phase 2 reduced this to 15 incorrect alerts out of 43 on the same synthetic fixture. All 28 correct alerts remained. See the evaluation guide for timings and limitations.

### Targeted follow-up

The release follow-up passed 23 targeted Python checks and the Vite production build. The PostgreSQL read test served 800 populated search requests with eight workers, zero errors and 83.20 ms p95 latency. Keyboard checks covered focus return and map pin placement. These checks supplement the earlier full suites. See [testing](../TESTING.md) for scope and manual speech checks.

The current Windows preview runs cached MiniLM and CLIP. A later 20-test integration pass and a live PostgreSQL API check verified 384-dimensional text and 512-dimensional image vectors, score explanations and missing-image handling. SMTP configuration checks used a mock transport. Real delivery, live dictation and assistive technology certification remain unverified.

### Demonstration and discussion

1. Follow [Windows setup](../LOCAL_SETUP.md) and [the walkthrough](DEMO.md) with fictional data.
2. Demonstrate organization isolation, then opt in on both sides and inspect the limited shared summary.
3. Compare a matching pair. Explain why private evidence stays outside scoring and why missing photos change the denominator.
4. Accept custody, show the QR and verify the claim from a separate account. Complete the simulated handover.
5. Show the claimant receipt and explain why two recovered report rows count as one handover.
6. Run the [synthetic benchmark](EVALUATION.md) and discuss false alerts alongside recall.

### Limits and next validation

No consented evaluation dataset was supplied. Real SMTP delivery, live speech recognition, full assistive technology checks and sustained load remain open. Identity verification and retention policy are required before any real pilot. The system is suitable for a supervised local demonstration using fictional records.

[Architecture](../ARCHITECTURE.md) | [Database design](../DATABASE_DESIGN.md) | [API](../API_DOCUMENTATION.md) | [Security](../SECURITY.md) | [Test evidence](../TESTING.md)

## Phase 3 qualification

See [the readiness audit](PHASE3_AUDIT.md) and [new synthetic results](EVALUATION.md). On 14 matched queries all true pairs were in the first five, but the current policy sent seven correct alerts versus twelve previously. Demonstrate the ranked list even when there is no notification. The original shapes benchmark cannot establish real-world alert quality.

## Phase 4 qualification

The [Phase 4 notification replay](EVALUATION.md) supersedes the earlier alert counts. The previous seven correct and eleven incorrect automatic pairs became ten correct and ten incorrect on the same scenarios. The ranking and labels did not change. Four positive pairs still need manual review. These are synthetic diagnostic results. No real-world accuracy estimate is available.
