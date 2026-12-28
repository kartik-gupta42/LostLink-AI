# Delivery plan

The supplied brief ended during Phase 1. The remaining phase names group the requested features for this implementation.

| Phase | Scope | Verification |
|---|---|---|
| 1 | Windows setup, schema migration, navy UI | PostgreSQL 18 migration and Vite build |
| 2 | Registration, login, administrator roles | Auth and access tests |
| 3 | Lost and found reports, photos, place search, map | API validation and search tests. Map interaction needs manual review |
| 4 | Explainable matching | Local features and pgvector tested. Semantic model test pending |
| 5 | Claim, review, reservation, handover | Multi-account API tests |
| 6 | Recovery tags and notices | PNG decode, anonymous notification and revocation |
| 7 | Review dashboard and analytics | Aggregate API checks. Chart rendering needs manual review |
| 8 | QA, documentation and version control | See TESTING.md. Remote synchronization pending |

Before a wider pilot, verify campus identities, add retention and withdrawal workflows, test concurrent traffic, evaluate labeled matches and review privacy with campus staff.
