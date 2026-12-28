# LostLink AI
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

The reproducible shapes-v1 fixture pairs synthetic descriptions and generated shapes. The local combined ranker retrieved all 28 available positives within five positions, but 56 of 84 alerts were wrong. A top-five hit alone therefore does not make an alert trustworthy. The sample is too artificial to estimate real recovery rates. No pretrained accuracy or latency is claimed.

### Demonstration and discussion

1. Follow [Windows setup](../LOCAL_SETUP.md) and [the walkthrough](DEMO.md) with fictional data.
2. Demonstrate organization isolation, then opt in on both sides and inspect the limited shared summary.
3. Compare a matching pair. Explain why private evidence stays outside scoring and why missing photos change the denominator.
4. Accept custody, show the QR and verify the claim from a separate account. Complete the simulated handover.
5. Show the claimant receipt and explain why two recovered report rows count as one handover.
6. Run the [synthetic benchmark](EVALUATION.md) and discuss false alerts alongside recall.

### Limits and next validation

Pretrained downloads were blocked and no consented dataset was supplied. Real SMTP delivery, live speech recognition, full assistive technology checks and sustained load remain open. Identity verification and retention policy are required before any real pilot. The system is suitable for a supervised local demonstration using fictional records.

[Architecture](../ARCHITECTURE.md) | [Database design](../DATABASE_DESIGN.md) | [API](../API_DOCUMENTATION.md) | [Security](../SECURITY.md) | [Test evidence](../TESTING.md)
