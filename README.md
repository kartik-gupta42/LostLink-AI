# LostLink AI

University lost and found for local Windows demonstrations. Students publish reports and compare possible matches. A separate reviewer checks private evidence, reserves the item and records the physical handover.

[Windows setup](LOCAL_SETUP.md) · [Demo walkthrough](docs/DEMO.md) · [Tests](TESTING.md) · [Project plan](PROJECT_PLAN.md)

## Run locally

Follow the setup guide to create the database, install packages and generate a signing secret. Start FastAPI and Vite in separate terminals. Open [LostLink](http://localhost:5177) or the [API schema](http://127.0.0.1:8017/docs).

- Search open reports, filter by type and explore approximate map pins.
- Compare your reports using weighted text, image, distance and date signals.
- Link a lost report to a private claim. Follow its progress through approval and handover.
- Download a revocable QR recovery tag. A finder can report a drop-off without seeing the owner's contact details.
- Review claim evidence, track handovers and inspect counts by category from an administrator account.

Local feature matching runs without model downloads. Semantic matching requires MiniLM and CLIP weights. OpenStreetMap tiles need internet access. No paid API, Docker or deployment is required.

## Reference

[Architecture](ARCHITECTURE.md) · [Database](DATABASE_DESIGN.md) · [API](API_DOCUMENTATION.md) · [Matching](AI_MATCHING_DESIGN.md) · [Security and limitations](SECURITY.md)

Official repository · [kartik-gupta42/LostLink-AI](https://github.com/kartik-gupta42/LostLink-AI).
