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
| PostgreSQL 18 with pgvector | 30 passed, 1 pretrained model test skipped |
| SQLite and NumPy | 28 passed, 3 skipped including PostgreSQL migration and row locking |
| Alembic | 003 at head, no new upgrade operations detected |
| Vitest | 5 passed |
| Vite production build | Passed |
| Browser smoke check | Public search, synthetic account registration, workspace and organization form, sign-out |
| Local evaluator | Three synthetic queries, five candidates. Combined, text-only and image-only outputs generated |

The database runs overlap. Tests use isolated schemas or temporary SQLite files. Coverage includes legacy data migration, application approval and suspension, hierarchy boundaries, invitations, unauthorized record and media access, scoped search and totals, mutual discovery consent, duplicate resolution, claim evidence, simultaneous approvals, custody QR decoding, handover, passport revocation, dashboard counts, rate limits, session revocation and event revision access. Digest tests use an injected sender. No email was sent. Both Python runs reported two upstream deprecation warnings.

Cached dependencies were used. The model download was blocked and weights were absent. The test pass excludes clean installation, real pretrained inference, representative accuracy, real SMTP, full browser role transitions, live microphone input, accessibility certification, map tile availability and sustained load. See docs/DEMO.md for manual steps.
