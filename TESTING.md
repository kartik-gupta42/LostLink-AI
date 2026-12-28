# Verification

Run from backend with dependencies installed. SQLite is the default isolated test database. To use PostgreSQL, set TEST_DATABASE_URL to a dedicated test database URL first. The role must have permission to create disposable schemas. Tests create and remove randomly named schemas. Never point tests at a shared database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\frontend
npm.cmd test
npm.cmd run build
```

Set TEST_MODELS=1 in the backend terminal to enable the additional real MiniLM and CLIP integration test after running scripts/setup-models.ps1. Inference uses the local cache.

## Windows checks at revision 003

| Check | Observed result |
|---|---|
| PostgreSQL 18 with pgvector | 36 passed, 1 pretrained model test skipped |
| SQLite and NumPy | 34 passed, 3 skipped including PostgreSQL migration and row locking |
| Alembic | 003 at head, no new upgrade operations detected |
| Vitest | 6 passed |
| Vite production build | Passed |
| Browser smoke check | Three-account walkthrough in an isolated PostgreSQL schema, map pins, matching, claim, custody, handover and notices |
| Local evaluator | 32 synthetic queries and 32 candidates on shapes-v1. See docs/EVALUATION.md |

The database runs overlap. Tests use isolated schemas or temporary SQLite files. Coverage includes legacy data migration, application approval and suspension, hierarchy boundaries, invitations, unauthorized record and media access, scoped search and totals, mutual discovery consent, duplicate resolution, claim evidence, simultaneous approvals, custody QR decoding, handover, passport revocation, dashboard counts, rate limits, session revocation and event revision access. Digest tests use an injected sender. No email was sent. Both Python runs reported two upstream deprecation warnings.

Cached dependencies were used. The model download was blocked and weights were absent. The test pass excludes clean installation, real pretrained inference, representative accuracy, real SMTP, all-role browser coverage, live microphone input, accessibility certification and sustained load. See docs/DEMO.md for manual steps.

## Release checks on 28 December 2026

The browser walkthrough used a separate PostgreSQL schema with a synthetic owner, finder and independent reviewer. The owner created a lost report and the finder published a matching item. The owner opened the breakdown and submitted linked private evidence. The reviewer accepted custody, checked the QR download control, approved the claim and recorded a simulated handover. Both reports were recovered. The claimant saw the receipt and three alerts. The platform showed one handover. The normal schema contained none of these test accounts or wallet reports after switching back.

Leaflet loaded tiles, zoomed and displayed a rounded pin. The pin was removed before publishing. Hindi was selectable. No microphone capture was performed. Keyboard focus styles, reduced motion and map labels were added. Assistive technology and the full mobile flow still need manual review.

During browser testing six HTTP connections were occupied while a report stalled. Background tabs now release their event stream and polling timer, covered by a Vitest lifecycle test. The successful walkthrough ran on a separate preview origin. The exact original multi-tab load has not been reproduced after the fix. Route keys were separated after repeated navigation left duplicate filters. Browser checks then found one filter panel on Explore and none on the review and custody screens.

A local HTTP smoke run issued 100 GET requests to /api/public with four concurrent workers, using an empty public result. All returned 200. Median latency was 12.04 ms and p95 was 17.11 ms. This excludes populated search, uploads and inference. The measurement preceded the final streamed body guard. Regression tests cover oversized declared and streamed input, expired database sessions, redacted validation errors and a mocked SMTP TLS envelope.
