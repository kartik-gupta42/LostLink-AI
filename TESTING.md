# Verification

Run from backend with dependencies installed. SQLite is the default isolated test database. To use PostgreSQL, set TEST_DATABASE_URL to a dedicated test database URL first. The role must have permission to create disposable schemas. Tests create and remove randomly named schemas. Never point tests at a shared database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\frontend
npm.cmd test
npm.cmd run build
```

Set TEST_MODELS=1 in the backend terminal to enable the additional real MiniLM and CLIP integration test after running scripts/setup-models.ps1. Inference uses the local cache.

## Checks performed on Windows

| Check | Result |
|---|---|
| PostgreSQL 18 with vector extension, Alembic revision 002 | Migrated to head |
| PostgreSQL integration tests | 20 passed, 1 optional model test skipped |
| SQLite and NumPy fallback | 20 passed, 1 optional model test skipped |
| Vitest search, visibility, history and validation formatting | 5 passed |
| Vite production build | Passed with separate map, React and chart bundles |
| Preview smoke check | Registered synthetic accounts, checked theme switching, dashboard filter state, report dialog, profile rename, logout and global logout. Verified pgvector through the frontend proxy |

The backend suites cover cookie auth, permission checks, duplicate accounts and claims, sanitization and upload validation, score ordering, missing photos, NumPy parity, competing claims, rejection, independent review, invalid transitions, recorded handover, counts, notices, QR decoding, cooldown and revocation. Synthetic fixtures verify behavior only.

Cached packages were used because registry access was blocked. Standard clean installation, semantic model inference, full browser walkthrough, map tile loading, accessibility, load and race testing remain unverified. Two upstream Python deprecation warnings were observed. See docs/DEMO.md for manual acceptance steps.

## Local iteration

Twenty backend cases run on each database. They include edit and withdrawal permissions, claim locks, session replay after logout, password rotation, cross-device logout, image layout differences, sparse image handling, category penalties, missing weights, mixed engines and evaluation arithmetic. The two database runs cover the same cases. The frontend suite checks filtering, error formatting and report counts.

Model packages imported from an isolated local cache. The offline model check failed because pretrained weights were absent and the network blocked their download. No held-out dataset was available. No accuracy results are claimed. Mobile layout, email workflows, concurrent traffic and a complete multi-account browser walkthrough remain outside this test pass.
