# Phase 3 audit | 29 December 2026

**Decision: local demonstration only.** The platform supports the recovery lifecycle with independent human decisions. The new [scenario benchmark](EVALUATION.md) exposed missed notifications despite strong top-five retrieval. [Security boundaries](../SECURITY.md) remain release blockers.

## Inventory and coverage

| Area | Verified behavior | Limits |
|---|---|---|
| Authentication and settings | Browser signup, sign-in, logout, rename, change password and revoke all. API expiry, invalidation and validation tests | No verified mailbox or self-service email recovery |
| Individual and organization reports | Browser create with PNG, edit, withdraw, browse, map toggle and keyboard pin. API filters, invalid input, private access and redaction | Public tags and free text need careful handling |
| Matching | Offline MiniLM 384 and CLIP 512, semantic and legacy modes, pgvector/NumPy agreement, missing image, explanations and reindex rollback | Per-candidate SQL calls, missed alerts, synthetic validation only |
| Claims | Private proof, evidence exchange, independent decision, rejection, competing claims, race handling and receipt | Identity and possession remain manual checks |
| Custody and recovery | Accept, store, transfer, decode QR, inspect history, complete handover, notifications and audit | Simulated physical pickup. No device-camera test |
| Passports | Generate, open finder page, notify, revoke, reject revoked or repeated submissions | Bearer URL can be forwarded |
| Operations | Review matches, compare, dismiss and merge duplicates, hide and restore, analytics | No long-term audit retention validation |
| Organizations | Register, activate, switch, update, upload logo, configure policy, create branch, invite and accept. Backend tests include nested places and staff assignment | Assignment is exact-place, not recursive branch authority |
| Platform | Admin overview, policy update and activation in browser. Suspension, role restrictions and cross-organization consent via API | Platform access seeded only for a synthetic reviewer |
| Notifications and optional interfaces | Inbox, read state, event tests, operator tools, SMTP configuration tests, static voice controls | No real mailbox, microphone, third-party tiles or live speech verification |

## Test environment and integrity

The normal database ran PostgreSQL 18 on loopback port 55483, pgvector 1.0.0 and migration 003. Normal counts before and after were one user, zero reports and zero claims. Browser work used a separate newly migrated QA database with its own signing key, synthetic accounts, a real FastAPI server and a Vite preview on ports 8193 and 5193. The QA database was retained separately. Automated tests used disposable schemas. No application migrations, weights or thresholds changed. No production rollout.

## Browser checks

Headless Chrome 158 ran against a production build. Two successful walkthroughs used temporary browser automation and isolated sessions. A synthetic reviewer received explicit role setup in QA. The test submitted and verified every approval or rejection through the UI. No automatic ownership decision was added.

1. An owner and finder registered, signed out and signed back in. Both uploaded the same synthetic wallet image with matching details. The real matches endpoint returned 100 for all four signals, as expected for identical inputs. The owner submitted linked private evidence.
2. The reviewer recorded acceptance, storage and transfer. OpenCV decoded the downloaded custody QR and Chrome opened its authenticated history. The reviewer approved the claim, confirmed simulated handover and checked the audit action. The claimant saw the receipt, notification and recovered report. A separate claim was rejected.
3. The owner generated a passport. An anonymous browser submitted the finder form. Backend tests also decoded passport pixels, checked throttling and verified revocation. Organization registration, platform activation, workspace switching and invitation acceptance succeeded.
4. Additional checks exercised profile and password changes, sign-out-all, logo and policy changes, branch creation, report editing and withdrawal, duplicate dismissal and merge, moderation, notice acknowledgement and passport revocation.
5. The main route checks covered /, /mine, /claims, /tags, /inbox, /organizations, /operations and /platform at 390 and 1280 pixels. The review chart tooltip initially overflowed by 147 px on resize. The corrected walkthrough detected no horizontal overflow or uncaught page errors. Public, return and custody links were exercised separately. Keyboard pin placement and Escape worked. A simulated public-search 503 displayed an error without stale results or a false empty state.

This is sampled browser coverage. Staff restrictions, additional proof exchanges and concurrency received API tests. Every form permutation, browser/OS combination, pagination boundary, assistive technology and hardware workflow has not been certified. The temporary browser harness is outside Git. Use [the demonstration guide](DEMO.md) and [test commands](../TESTING.md) for repeat checks.

## Reliability and performance

These are local measurements. Each warm microbenchmark excludes one warmup. The image was one generated 240 by 180 PNG. Database calls used a single warm session with seven synthetic reports at measurement time. Values are milliseconds.

| Workload | Samples | Median | p95 |
|---|---:|---:|---:|
| Preprocess and re-encode | 40 | 0.895 | 1.964 |
| MiniLM single text | 20 | 8.90 | 10.02 |
| CLIP single image | 20 | 81.21 | 126.65 |
| pgvector cosine, 384 values | 100 | 0.98 | 1.49 |
| pgvector cosine, 512 values | 100 | 1.23 | 1.39 |
| Scoped ordered report projection | 100 | 0.158 | 0.359 |

Ten sequential private multipart submissions using the 1,083-byte PNG returned 201. Median total latency was 119.74 ms, maximum 135.37 ms. Private visibility bypasses matching. The pgvector calls used the application's bound cosine query with self-pairs. Neither test predicts large-corpus latency.

The final 64-report public-search workload used eight workers after 16 warmups. All 800 timed requests passed status, result-count and field checks in 4.62 s (173.08 requests/s). Median 38.99 ms, p95 88.39 ms, p99 198.43 ms. Earlier runs ranged from 102.83 to 149.93 requests/s. This is a short read-only test, excluding concurrent AI writes and sustained load.

A temporary test dependency pointed health checks to an unavailable local database port. Status went from 200 to 503 and back to 200 when restored. No live database was stopped for this exercise. Mid-transaction recovery, failover and restoration from backup remain untested. An invalid local MiniLM directory raised 503 in the semantic probe. Semantic startup requires both models. Explicit local mode remained available. Switching an indexed deployment requires the documented reindex procedure.
