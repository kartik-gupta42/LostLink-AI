# LostLink AI

**29 December 2026 · Windows local build.** Start with [the isolated demo](LOCAL_SETUP.md), then follow [the four-role walkthrough](docs/DEMO.md). The standard API launcher upgrades its configured database. Use the demo launcher to preserve the original installation.

[Academic report](docs/REPORT.md) · [Viva preparation](docs/VIVA.md) · [Acceptance record](docs/SUBMISSION.md) · [Benchmark](docs/EVALUATION.md)

This revision adds optional mailbox verification and reset, account and membership suspension, complaint review, date-filtered summaries, visibility filters, sorting and read-history grouping. The local semantic benchmark produced ten correct and ten incorrect eligible alerts. Claims still require human verification.

Lost and found for individuals, universities, transport hubs, offices, hotels and other venues. Each organization manages its own reports, locations and staff. A separate reviewer checks private evidence, reserves the item and records the physical handover.

[Windows setup](LOCAL_SETUP.md) · [Demo walkthrough](docs/DEMO.md) · [Tests](TESTING.md) · [Project plan](PROJECT_PLAN.md)

## Run locally

Follow the setup guide to create the database, install packages and generate a signing secret. Start FastAPI and Vite in separate terminals. Open [LostLink](http://localhost:5177) or the [API schema](http://127.0.0.1:8017/docs).

- Explore live counts, filter by type and use approximate map pins. Change themes from the header.
- Edit or withdraw your own open reports before a claim enters review.
- Update your name, rotate your password or end all sessions in Account settings.
- Compare your reports using weighted text, image, distance and date signals.
- Link a lost report to a private claim. Follow its progress through approval and handover.
- Download a revocable QR recovery tag. A finder can report a drop-off without seeing the owner's contact details.
- Review claim evidence, track handovers and inspect counts by category from an administrator account.

Local feature matching runs without model downloads. Semantic matching requires MiniLM and CLIP weights. OpenStreetMap tiles need internet access. No paid API, Docker or deployment is required.

## Choose a workspace

[Public search](http://localhost:5177/public) shows limited summaries. Sign in to create reports. New accounts start in **Individual users**, a shared workspace where all members can browse open organization-visible reports. Choose Private to keep a report out of discovery.

Register an organization in [Organizations](http://localhost:5177/organizations). A platform administrator activates it. Owners can then invite existing accounts, configure visibility and add places. Staff use [Custody](http://localhost:5177/operations) to accept items and track transfers. Approval and handover require independent human review. See the Windows guide for platform administrator setup.

[Submission report](docs/SUBMISSION.md) and [reproducible evaluation](docs/EVALUATION.md) summarize the release checks and limitations.

## Reference

[Architecture](ARCHITECTURE.md) · [Database](DATABASE_DESIGN.md) · [API](API_DOCUMENTATION.md) · [Matching](AI_MATCHING_DESIGN.md) · [Security and limitations](SECURITY.md)

Official repository · [kartik-gupta42/LostLink-AI](https://github.com/kartik-gupta42/LostLink-AI).

For model readiness use scripts/setup-models.ps1. See [evaluation guidance](docs/EVALUATION.md) before measuring performance on real reports.
