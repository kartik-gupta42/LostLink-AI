# Delivery plan

These eight groups track the original application and the multi-organization extension.

| Phase | Scope | Verification |
|---|---|---|
| 1 | Windows setup, schema migration, navy UI | PostgreSQL 18 migration and Vite build |
| 2 | Registration, login, administrator roles | Auth and access tests |
| 3 | Lost and found reports, photos, place search, map | API validation and search tests. Map interaction needs manual review |
| 4 | Explainable matching | Local features and pgvector tested. Pretrained inference verified through the report API |
| 5 | Claim, review, reservation, handover | Multi-account API tests |
| 6 | Recovery tags and notices | PNG decode, anonymous notification and revocation |
| 7 | Review dashboard and analytics | Aggregate API checks. Chart rendering needs manual review |
| 8 | QA, documentation and version control | See TESTING.md. Remote publication pending connectivity |

Before a wider pilot, verify campus identities, add retention policies, test concurrent traffic, evaluate labeled matches and review privacy with campus staff.

## Multi-organization extension

- Revision 003 and membership checks preserve legacy records and separate organization workspaces.
- Owners manage policies, invitations and location trees. Staff handle item custody. Platform operators manage approvals and activity.
- Search, guest summaries, bilateral recommendations, moderation, duplicate review and private evidence exchanges are integrated.
- Event streams, operator-assisted recovery and optional email digests supplement the existing notification and session flows.

Remaining validation includes held-out evaluation, actual SMTP delivery, assistive technology, microphone input, mobile browsers, wider role and mobile walkthroughs and sustained load testing. See TESTING.md for the verified scope.
