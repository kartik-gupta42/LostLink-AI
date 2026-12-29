# Verification

## Acceptance run on 29 December 2026

| Environment | Result |
|---|---|
| PostgreSQL, isolated schemas, cached models and load check | 65 passed in 71.89 s |
| Clean Python 3.12, SQLite, default discovery | 58 passed and 6 skipped in 42.14 s |
| Vitest and Vite | 7 passed, production build passed |
| Separate offline npm ci and build | 192 packages installed, build succeeded |

The PostgreSQL run used TEST_MODELS=1, PGVECTOR=auto, HF_HUB_OFFLINE=1 and two OpenMP threads. In backend, set TEST_DATABASE_URL only for a disposable PostgreSQL database and run the following in the virtual environment.

```powershell
python -m pytest -q -s test_governance.py test_completion.py test_workflow.py test_tenants.py test_matching.py load_check.py test_upgrade.py
```

The measured run used a local-only Python socket guard and disabled external pytest plugins. Tests cover OTP purpose, replay, expiry, attempts, mock delivery failure, cross-tenant consent, membership suspension, private search, complaints, admin access, concurrent review, missing models, image limits, migration preservation and simulated database unavailability. SQLite skips PostgreSQL and model-dependent scenarios. The clean environment warned of a Starlette TestClient deprecation.

Chrome exercised the live semantic API in an isolated workspace. Photo submissions returned 201, all four match signals reached 100 for identical synthetic inputs, and claim submission, custody acceptance, storage, transfer, QR decoding, approval, handover, inbox, passport sighting and admin summaries succeeded. Tested pages showed no horizontal overflow at 390 or 1280 pixels and no captured page exceptions. The live complaint appeared in the reviewer inbox after 1.434 s in one run. Marking it read and closing the complaint succeeded. Arrow and Enter pin selection, Escape dismissal and deliberately blocked map tiles worked.

**Manual follow-up.** On localhost, allow the microphone with consent, choose English, dictate a fictional item and check the editable transcription. Repeat in Hindi, then stop mid-utterance, deny permission, type a correction and verify the submitted description. Chrome denial and typed fallback passed for both language selections. No successful microphone capture was observed. Check online tile rendering separately. Use NVDA to check focus order, form errors, chart alternatives and live announcements. Record browser version, contrast results and any exceptions.

**Recovery drill.** Use pg_dump -Fc against the synthetic database, create another empty database and use pg_restore --exit-on-error without clean. Before browser writes, source and restore each had revision 005, four users, four memberships, four reports, three notices, zero claims and zero audit events. The original database remained at 003 with two users and no reports or claims.

Run from backend with dependencies installed. SQLite is the default isolated test database. To use PostgreSQL, set TEST_DATABASE_URL to a dedicated test database URL first. The role must have permission to create disposable schemas. Tests create and remove randomly named schemas. Never point tests at a shared database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\frontend
npm.cmd test
npm.cmd run build
```

Set TEST_MODELS=1 in the backend terminal to enable the additional real MiniLM and CLIP integration test after running scripts/setup-models.ps1. Inference uses the local cache.

## Earlier Windows checks at revision 003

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

At the time of the earlier regression run, model downloads were blocked. The later semantic integration results below supersede that limitation. The test pass excludes clean installation, real pretrained inference, representative accuracy, real SMTP, all-role browser coverage, live microphone input, accessibility certification and sustained load. See docs/DEMO.md for manual steps.

## Release checks on 28 December 2026

The browser walkthrough used a separate PostgreSQL schema with a synthetic owner, finder and independent reviewer. The owner created a lost report and the finder published a matching item. The owner opened the breakdown and submitted linked private evidence. The reviewer accepted custody, checked the QR download control, approved the claim and recorded a simulated handover. Both reports were recovered. The claimant saw the receipt and three alerts. The platform showed one handover. The normal schema contained none of these test accounts or wallet reports after switching back.

Leaflet loaded tiles, zoomed and displayed a rounded pin. The pin was removed before publishing. Hindi was selectable. No microphone capture was performed. Keyboard focus styles, reduced motion and map labels were added. Assistive technology and the full mobile flow still need manual review.

During browser testing six HTTP connections were occupied while a report stalled. Background tabs now release their event stream and polling timer, covered by a Vitest lifecycle test. The successful walkthrough ran on a separate preview origin. The exact original multi-tab load has not been reproduced after the fix. Route keys were separated after repeated navigation left duplicate filters. Browser checks then found one filter panel on Explore and none on the review and custody screens.

A local HTTP smoke run issued 100 GET requests to /api/public with four concurrent workers, using an empty public result. All returned 200. Median latency was 12.04 ms and p95 was 17.11 ms. This excludes populated search, uploads and inference. The measurement preceded the final streamed body guard. Regression tests cover oversized declared and streamed input, expired database sessions, redacted validation errors and a mocked SMTP TLS envelope.

## Outstanding-task verification

The full suite counts above are from the earlier cycle. This follow-up ran 22 selected tests and one additional PostgreSQL alert delivery test. All 23 passed. Run the following in backend with dependencies installed and TEST_DATABASE_URL set to a dedicated PostgreSQL test instance.

```powershell
python -m pytest -q test_matching.py test_workflow.py::test_smtp_configuration test_workflow.py::test_smtp_envelope_without_network test_workflow.py::test_recovery test_tenants.py::test_consent_and_redaction test_tenants.py::test_pages_and_events test_tenants.py::test_alert_suppression_preserves_browsable_matches
python -m pytest -s -q load_check.py
```

The tests cover image sanitization from RGBA to 960 x 480 RGB JPEG, 192 local histogram values, cosine comparison, missing models, weight normalization, ties, incomparable evidence, delivery, claim recovery and scoped access. A separate API assertion confirmed that both results remained browsable while the weaker one generated no alert. Vite built 2,157 modules successfully. The earlier Vitest and SQLite suites were not repeated.

### Pretrained readiness and SMTP

The initial offline probes failed before the user installed both models. The later offline verification below passed. From the root on a connected Windows machine run the following in PowerShell.

```powershell
.\scripts\setup-models.ps1
.\scripts\setup-models.ps1 -Offline
```

This installs requirements-ai.txt, downloads both encoders, checks dimensions and distinct inputs, then runs the optional semantic API test. For an offline transfer use the complete exports described in [Windows setup](LOCAL_SETUP.md). Leave MATCH_ENGINE=local until checks pass. Back up data and stop writes before changing engines. Follow the reindex instructions there.

No SMTP variables were configured. Mock tests verified rejection of missing settings, incomplete credentials and invalid ports before connection, TLS certificate verification, default port 465, optional login and the generic message. No external mail was sent. For delivery, configure SMTP_HOST and SMTP_FROM and provide SMTP_USER and SMTP_PASSWORD together if required. Use a verified consenting member with a new unread notification. Run python account_tools.py recipient@example.test --digest 2 from the configured backend, substituting the member and organization ID. Confirm inbox receipt and repeat to check duplicate suppression.

### Local HTTP measurement

The opt-in test starts Uvicorn on an ephemeral loopback port with 64 public synthetic reports in a disposable schema. Eight workers perform 16 warm-up reads then 800 timed GET requests, equally divided across first page, second page, found only and wallet category. It checks successful HTTP status, expected row counts and absence of photo and secret fields.

The measured PostgreSQL run took 4.44 seconds, or 180.12 requests/s, with zero errors. Median latency was 39.04 ms, p95 was 83.20 ms and p99 was 119.94 ms. The test excludes writes, live inference, wide-area networking and sustained traffic. It measures this local setup only.

### Accessibility

Browser checks covered Tab from the theme switch to email and from email to password, Enter to open the report form, initial Close focus, map disclosure, keyboard panning, Enter to place a pin, keyboard removal and Escape to return focus to Report item. The accessibility tree exposed names for the workspace selector, icon controls, dialog, report fields, language selector and map. Pin removal initially lost focus. After correction, the picker retained focus and Escape restored the invoking button.

Computed colour checks on the login form gave dark public-link contrast of 9.49:1 after correction from 2.63:1. Light and dark placeholder ratios were 6.01:1 and 7.92:1. Light and dark field boundaries measured 3.74:1 and 5.48:1. The light focus outline measured 6.86:1 against white. This was a targeted inspection without a live screen reader.

### Manual voice acceptance checklist (pending)

- [ ] Open localhost in a speech-capable browser with a working microphone. Use a fictional account and select Report item. Record browser version and permission state. Speech may go to a browser service.
- [ ] Choose English (en-IN). Select Dictate description, grant microphone access and say "Blue bag near the library". Stop and confirm the text appears once and can be edited.
- [ ] Choose Hindi (hi-IN). Repeat by saying "पुस्तकालय के पास नीला बैग". Verify the transcript, script and punctuation and confirm previously entered text is preserved.
- [ ] Edit the transcript, submit a synthetic report and verify the saved description under My reports.
- [ ] Deny permission and retry. Verify an error or fallback explanation, a usable text field and no unintended submission. Check Stop, cancellation and closing the dialog while listening.
- [ ] In a browser without speech support verify the typed workflow. Record actual outcomes separately for both languages without capturing sensitive audio.

## Semantic integration evidence, 28 December 2026

The Windows backend virtual environment loaded both cached encoders in offline mode. The API used FastAPI and pgvector 1.0.0 on PostgreSQL 18 with revision 003. The normal preview had zero reports before and after the isolated checks. A private custom-format backup of public was created and its archive listing checked. No live report or table needed conversion.

Run the same focused tests from the repository root with the model cache available. Leave TEST_DATABASE_URL unset for the temporary SQLite fixtures used in this test run.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
$env:TEST_MODELS = "1"
Set-Location backend
.\.venv\Scripts\python.exe check_models.py
.\.venv\Scripts\python.exe -m pytest -q test_workflow.py::test_semantic_models test_workflow.py::test_reindex_failure_rolls_back test_workflow.py::test_location_ranking_and_fallback test_matching.py
```

Result: 20 passed in 17.18 seconds. The integration test converts a local fixture, checks normalized persisted embeddings, compares photo and no-photo results, verifies private fields are omitted and checks cached encoder reuse. An injected second-row failure verifies rollback. The separate PostgreSQL HTTP run below exercised the real vector operator.

### Live API evidence

Two fictional accounts submitted three multipart reports through Uvicorn in a separate PostgreSQL schema. All three POST /api/reports responses returned 201. GET /api/reports/{id}/matches returned 200. The query was a navy wallet with a generated image. The candidate described a blue card holder with a different generated image. The third report used the same candidate description without an image. The location was identical and the date gap was one day.

| Candidate | Engine | Text | Image | Location | Date | Combined |
|---|---|---:|---:|---:|---:|---:|
| With photo | semantic | 77 | 99 | 100 | 87 | 89 |
| Without photo | semantic | 77 | unavailable | 100 | 87 | 84 |

Both responses explained the date gap, matching place, matching colour and absent brand. The second also said "Photo comparison unavailable". Neither response included raw embeddings, author ID or the private clue. Independent pgvector and NumPy comparisons matched the API score, reasons and explanation. PostgreSQL contained two 384/512 pairs and one 384/null pair.

With that test server stopped and its isolated schema backed up, the same three synthetic rows were reindexed into local 2048/192 features and back to semantic 384/512. The no-photo row remained without an image vector. Report IDs and every non-feature column were compared before, inside and after the transactions and remained identical. The normal preview serves [live startup evidence](http://localhost:5177/api/health) without exposing the test database.

## Phase 2 regression on Windows

With TEST_MODELS=1, HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, PGVECTOR=auto and TEST_DATABASE_URL pointing to PostgreSQL 18 with pgvector 1.0.0, run from backend using the project environment

```powershell
python -m pytest -q test_matching.py test_workflow.py test_tenants.py
```

The initial run passed 44 tests in 41.05 seconds using disposable test schemas. FastAPI TestClient covered genuine semantic report submissions, ranked retrieval, suppressed notifications, tied results, pgvector and NumPy agreement, missing images, rejection of omitted descriptions, claim safety, duplicate moderation and tenant consent. The evaluator separately checks unavailable descriptions after validation. See [Phase 2 measurements](docs/EVALUATION.md) for the unchanged fixture, arrival replays and ablations.
After adding the cached-model alert regression, the matching suite alone passed 21 tests in 20.79 seconds, including both replay directions. These runs overlap.

## Phase 3 acceptance, 29 December 2026

See [the audit](docs/PHASE3_AUDIT.md), [security findings](SECURITY.md) and [independent scenarios](docs/EVALUATION.md). The final PostgreSQL run passed 53 tests in 55.99 seconds including the real migration, concurrency, load test and cached inference. Three focused SQLite checks also passed for branch reassignment, database outage and report throttling. These overlap the main suite. The corrected fixture creates places before reports to prevent a test foreign key binding to public.places.

From backend, supply TEST_DATABASE_URL through the environment for a dedicated PostgreSQL test database with pgvector and schema creation privileges. Test fixtures create and remove their own schemas. Use a fresh temporary directory.

```powershell
if (!$env:TEST_DATABASE_URL) { throw "Set the test database URL first" }
$env:TEST_MODELS = "1"
$env:PGVECTOR = "auto"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
.\.venv\Scripts\python.exe -m pytest -q -s --tb=short --basetemp="../.local/qa-$([guid]::NewGuid())" test_matching.py test_workflow.py test_tenants.py test_upgrade.py load_check.py
```

The frontend production build passed and six Vitest tests passed. The existing checkout lacked the Vite npm command shim. Bundled config loading also received a parent directory permission error. The equivalent direct Node commands below ran from frontend with the installed dependencies and existing Vite configuration.

```powershell
node --input-type=module -e "import {build} from 'vite';import config from './vite.config.js';await build({...config,configFile:false})"
node node_modules/vitest/vitest.mjs run --configLoader native
```

## Phase 4 notification acceptance, 29 December 2026

With the same PostgreSQL and offline model environment described above, run test_matching.py, test_workflow.py and test_tenants.py. The final targeted run passed 58 tests in 53.13 seconds. Coverage includes cached model inference and pgvector, missing images and descriptions, repeated or generic text, chronological and category contradictions, image-only support, close alternatives, duplicate report retention, per-recipient grouping, review requests, private reports, tenant scope, consent and unchanged claim permissions. Run calibrate.py for the [threshold sweep](docs/EVALUATION.md).

Vitest passed six tests. The production build passed. An isolated Chrome walkthrough used a real Vite preview, FastAPI and a separate PostgreSQL QA database. A synthetic reviewer received the review request and opened the candidate in Custody. The author saw strong, uncertain and incompatible labels, no private verification detail and one notice after an exact repeat. Checked at 390 and 1280 pixels without detected overflow or uncaught errors. A separate multipart submission and inbox check measured latency and duplicate handling. No application records or database migrations were used as test fixtures.
