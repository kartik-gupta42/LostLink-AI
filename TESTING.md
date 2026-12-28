# Verification

Run from backend with dependencies installed. SQLite is the default isolated test database. To use PostgreSQL, set TEST_DATABASE_URL to a dedicated test database URL first. The role must have permission to create disposable schemas. Tests create and remove randomly named schemas. Never point tests at a shared database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\frontend
npm.cmd test
npm.cmd run build
```

Set TEST_MODELS=1 in the backend terminal to enable the additional real MiniLM and CLIP integration test after installing requirements-ai.txt. It may download weights.

## Checks performed on Windows

| Check | Result |
|---|---|
| PostgreSQL 18 with vector extension, Alembic revision 001 | Migrated to head |
| PostgreSQL integration tests | 6 passed, 1 optional model test skipped |
| SQLite and NumPy fallback | 6 passed, 1 optional model test skipped |
| Vitest search, visibility, history and validation formatting | 4 passed |
| Vite production build | Passed with a chart chunk size warning |
| Preview smoke check | Registration screen opened. Proxied health endpoint returned online and pgvector true |

The backend suites cover cookie auth, permission checks, duplicate accounts and claims, sanitization and upload validation, score ordering, missing photos, NumPy parity, competing claims, rejection, independent review, invalid transitions, recorded handover, counts, notices, QR decoding, cooldown and revocation. Synthetic fixtures verify behavior only.

Cached packages were used because registry access was blocked. Standard clean installation, semantic model inference, full browser walkthrough, map tile loading, accessibility, load and race testing remain unverified. Two upstream Python deprecation warnings were observed. See docs/DEMO.md for manual acceptance steps.
