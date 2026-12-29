# Windows setup

## Restart this prepared demo without upgrading the original database

If the local PostgreSQL cluster is stopped after reboot, first check it from the repository root. Only run the start command when status reports that this cluster is stopped.

```powershell
$pg = 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe'
& $pg status -D .\.local\pg
# Only if stopped
& $pg start -D .\.local\pg -l .\.local\final\postgres.log -o '-p 55483 -h 127.0.0.1'
```

From the repository root, in the first PowerShell window run

```powershell
Set-Location backend
$env:MATCH_ENGINE='semantic'
$env:HF_HUB_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:OMP_NUM_THREADS='2'
.\.venv\Scripts\python.exe demo.py serve
```

In a second window from the root run

```powershell
Set-Location frontend
npm.cmd run build
npm.cmd run preview
```

Open [health](http://localhost:5177/api/health) and [the application](http://localhost:5177/). Use [the prepared demonstration](docs/DEMO.md). The demo uses local PostgreSQL connection settings from backend/.env with the database name replaced. Its transient signing secret invalidates sessions on restart. SMTP is disabled. The semantic database must stay in semantic mode. Stop the prior server before launching another on the same port.

For another machine, install the dependencies below, create a second, empty local PostgreSQL database with a unique name beginning ll_final_ and enable vector there. In a fresh checkout create .local/final and save only the new name in .local/final/dbname as ASCII. With the same backend environment as above run demo.py migrate then demo.py seed using the virtual environment interpreter. The seed command refuses populated databases or existing credential files. Use a local, query-free PostgreSQL URL pointing at a different database in backend/.env. Run scripts/setup-models.ps1 before semantic setup or use its -Offline switch with cached weights. Use npm.cmd ci with the committed lockfile.

**Mail setup for the normal API.** Set SMTP_HOST, SMTP_PORT (implicit TLS, default 465), SMTP_FROM and the SMTP_USER and SMTP_PASSWORD pair in the ignored backend/.env. Set REQUIRE_EMAIL_VERIFICATION=true after verifying authorized delivery. Existing unverified accounts should use Forgot password to verify. Leave it false for offline demonstrations. If email is unavailable, reset cannot proceed. Verify local cache overrides MINILM_DIR and CLIP_DIR point to complete model directories. If semantic startup fails, repair the cache before serving that database. Use MATCH_ENGINE=local for a fresh lightweight installation.

**Database safety.** The normal start-api.ps1 below migrates the configured database. Do not use it for the existing unmigrated database until an authorized upgrade and tested backup. For an isolated cluster ensure PostgreSQL is running on the configured port. On this machine the existing service used port 55483. A 502 or 500 from the preview during startup can indicate the API is still loading models.

## Normal clean installation

Use PowerShell, Python 3.12, Node.js 22.12 or later, npm and PostgreSQL 18. Keep the API and UI on loopback. Run commands from the repository root unless indicated.

## 1. Database

In pgAdmin or psql, connect as a local database administrator. Create a dedicated role and an empty database. In psql use the password prompt.

```sql
CREATE ROLE lostlink LOGIN;
\password lostlink
CREATE DATABASE lostlink OWNER lostlink;
\connect lostlink
CREATE EXTENSION IF NOT EXISTS vector;
```

The last statement is optional. It requires pgvector installed for the server version. If unavailable, skip it. NumPy scoring works automatically. Set PGVECTOR=off to force it.

## 2. Install and configure

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
Set-Location ..\frontend
npm.cmd install
Set-Location ..
```

In backend/.env set JWT_SECRET to the generated value. Set DATABASE_URL to postgresql+psycopg2://lostlink:PASSWORD@127.0.0.1:5432/lostlink with a URL-encoded password or use a local PostgreSQL password file. Avoid synced locations for real secrets. Existing process environment variables take priority.

## 3. Start

In two separate PowerShell terminals from the root run the following commands, one per terminal.

```powershell
.\scripts\start-api.ps1
.\scripts\start-ui.ps1
```

The API script migrates to head. The UI script builds and serves a preview. For hot reload use npm.cmd run dev from frontend instead. Check [health](http://localhost:5177/api/health) and open [LostLink](http://localhost:5177). Stop each foreground process with Ctrl+C.

## 4. Assign a reviewer

Register a third account separately from the owner and finder. From backend run the following, replacing the example address with the registered reviewer's email. Refresh the page afterward.

```powershell
.\.venv\Scripts\python.exe promote.py reviewer@example.test
```

The development preview uses a separate local database on port 55483. Its current ignored backend/.env supplies the connection and signing secret. The following legacy environment block is only needed when that file is absent. To promote a registered reviewer in that running preview only, run these commands from the project root.

```powershell
$env:PYTHONPATH = "$pwd\backend\.deps"
$env:DATABASE_URL = "postgresql+psycopg2://lostlink:$(Get-Content .local/pw)@127.0.0.1:55483/lostlink"
python backend/promote.py reviewer@example.test
Remove-Item Env:DATABASE_URL, Env:PYTHONPATH
```

This temporary instance is separate from the normal setup. Use synthetic data. Do not commit or copy .local, backend/.deps or node_modules. Use a fresh checkout for a normal installation.

## 5. Activate the pretrained engine

From the project root run .\scripts\setup-models.ps1 to install AI dependencies in the backend virtual environment, download the models and check both encoders and the semantic API. The first run needs internet access and disk space. Use .\scripts\setup-models.ps1 -Offline to repeat the checks from cache. The script leaves the active engine and report data unchanged.

After successful checks, stop API writes and back up important records. Set MATCH_ENGINE=semantic in backend/.env. From backend run .\.venv\Scripts\python.exe reindex.py and restart the API only if it succeeds. To revert, set MATCH_ENGINE=local and repeat reindexing. Reindexing uses a single transaction. If it fails, restore the prior setting before starting the API.

## Git history

If you received LostLink-AI.bundle, clone it into a fresh sibling folder with git clone .\LostLink-AI.bundle ..\LostLink-review. In the new clone set the origin URL to https://github.com/kartik-gupta42/LostLink-AI.git and fetch origin. Inspect both histories before integrating. Never force-push over existing work.

## Multi-organization setup

1. Before first upgrading a legacy database, stop writers, take a private pg_dump backup and verify restoration in a separate database. The migration assumes a single previous institution. Optionally set $env:LEGACY_ORG_NAME = "GLA University" before the first upgrade to 003. Changing it later does not rename an existing organization.
2. Register a dedicated operator account. In the configured backend environment run the following with its actual address, then refresh and open [Platform](http://localhost:5177/platform).

```powershell
.\.venv\Scripts\python.exe promote.py operator@example.test --platform
```

For the temporary preview, use the environment block in section 4 and replace the promotion command with python backend/promote.py operator@example.test --platform before clearing the variables. No default operator or password is included.

3. Register an organization from a separate account. Activate it on Platform. Switch to the organization, configure locations and visibility and invite registered users. Invitees accept in Organizations. For the legacy workspace an operator can assign an existing account through Platform. The CLI --org ID option promotes an accepted member.

## Optional operator commands

Run these from backend in the configured Python environment only after verifying identity or consent. Replace the email and numeric organization ID.

```powershell
python account_tools.py registered@example.test --reset
python account_tools.py registered@example.test --digest 3
```

Reset prompts twice for a new password. Digest requires SMTP_HOST and SMTP_FROM and supports SMTP_PORT (default 465), SMTP_USER and SMTP_PASSWORD. Use a TLS-enabled server. Run on demand for verified subscribers. A committed digest records the latest unread ID per workspace and recipient. A crash between SMTP acceptance and commit may cause repeat delivery. In-app delivery works independently.

## Model diagnostics

Local matching is the default and needs no pretrained weights. In the backend environment with requirements-ai.txt installed, run python check_models.py for offline readiness or python check_models.py --download for explicit download and inference. The checker probes both models independently with two different inputs each. It requires finite, nonzero, distinguishable vectors of the expected sizes.

For a fully offline transfer, set MINILM_DIR and CLIP_DIR to trusted absolute directories containing complete Sentence Transformers exports for all-MiniLM-L6-v2 and clip-ViT-B-32. Leave these unset to use the standard Hugging Face cache. Keep weights outside Git. Restart after changing directories. Ensure the same weights are used for indexing and serving. A failed semantic check is a reason to retain local mode. Do not mix encoders in an existing index.

## Verified Windows activation on 28 December 2026

The local preview now uses the backend virtual environment and an ignored backend/.env containing MATCH_ENGINE=semantic and PGVECTOR=auto. The database is lostlink on loopback port 55483, schema public. This local configuration is intentionally excluded from version control. Fresh installations still default to local features. No MINILM_DIR or CLIP_DIR override was needed. Both encoders came from the current Windows user's Hugging Face cache.

Check the cache from the project root without downloading. Run as the same Windows user that downloaded the models.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
.\scripts\setup-models.ps1 -Offline
```

When switching an existing installation, stop API writes, confirm the database and schema, and back up before modifying derived embeddings. Use pg_dump with the correct host, port, database and registered role. Keep the resulting archive private. In backend/.env set MATCH_ENGINE=semantic and PGVECTOR=auto. Clear any stale process override with Remove-Item Env:MATCH_ENGINE -ErrorAction SilentlyContinue. If there are reports, run the reindex step before serving requests. The empty preview needed no report changes.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe reindex.py
if ($LASTEXITCODE) { throw "Restore the prior engine setting and inspect the error." }
Set-Location ..
```

With the configured PostgreSQL cluster running, start the API and UI in separate terminals as in section 3. For the existing preview only, if the port 55483 cluster is stopped, start it in another terminal from the root with the following command.

```powershell
& 'C:\Program Files\PostgreSQL\18\bin\postgres.exe' -D .local/pg -p 55483 -h 127.0.0.1
```

Open [API health](http://localhost:5177/api/health). Look for matching.engine semantic, matching.startup_probe synthetic, text dimensions 384 and image dimensions 512. Startup runs the report encoder on synthetic data before serving traffic. The first launch can take longer while models load. The endpoint never reads a user photo. To revert, stop writes, back up, switch to local, reindex populated databases and restart. PGVECTOR=off switches cosine calculation to NumPy without switching encoders.
