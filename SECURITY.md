# Local demonstration boundaries

## Local defensive review, 29 December 2026

- **High impact controls.** Session resolution rejects suspended users. Global suspension revokes session records. Workspace suspension leaves other memberships intact. Admin-only complaint decisions require the current organization. Regression tests verify private reports and other tenants cannot be flagged. Competing approvals yield one success and one conflict.
- **Authentication.** Password recovery and verification use purpose-bound HMAC digests, eight random digits, ten-minute expiry, five guesses and a one-minute resend interval. Per-address issuance is limited to four in 15 minutes. Password reset invalidates existing sessions. Tests caught a timezone conversion issue and verified the fix on PostgreSQL.
- **Medium residual risks.** Offline registration reveals duplicate addresses through the success status. Invitation lookup also signals account existence to authorized managers. Require verified registration for a non-demo installation. Rate limits are process-local. QR URLs act as bearer capabilities. Do not log request bodies, access URLs, codes or private evidence. Keep backups and the generated synthetic logins out of shared folders and Git.
- **Boundaries.** No permissive CORS middleware is enabled. Writes require X-LostLink and sessions use strict same-site cookies. Loopback HTTP lacks transport protection. The request limit is 6 MiB, the photo limit 5 MiB and decoded images are bounded. SQL filters use bound expressions and sorting uses a fixed allowlist. Keep ownership details out of reporter-written public text.
- **Dependencies.** The candidate frontend dependency audit initially reported one high and three moderate findings. The updated lockfile audit reported zero. The clean Python environment passed pip check. Automatic review blocked the separate Python vulnerability scan after an unexpected Visual Studio telemetry target. A current Python advisory review remains outstanding. These checks are internal and limited to the tested configuration.

Use synthetic records only. Registration accepts ordinary email addresses without mailbox verification. Check identity independently before inviting or promoting accounts. New signups share Individual users, including its open organization-visible descriptions and photos. Staff must independently verify a claimant and physical possession before recording pickup. Never include credentials or government identifiers in proof.

- Argon2 hashes passwords. JWTs expire after four hours and use a required server-side signing secret. Roles are loaded from the database. The local CLI bootstraps platform access. Owners and platform administrators grant organization roles.
- Cookies use HttpOnly, SameSite Strict and /api scope. Writes require a custom header. No cross-origin access is configured. Local HTTP lacks transport protection. Logout deletes the session record and clears the cookie. Password changes revoke all existing sessions and create a new session for the current browser.
- The application limits images to 5 MiB and 16 megapixels and re-encodes them without EXIF. Request validation enforces a 6 MiB declared and streamed body limit. Validation responses omit submitted input values. Sessions must satisfy both JWT and database expiry checks. Keep the server on loopback.
- Report verification details and evidence are excluded from open listings. Independent administrators can see private checks and email addresses. Decision notes and receipts are shared with claimants.
- QR tokens are bearer links. Revocation disables future scans. Finder messages are unverified. API logs should omit token paths.
- The database holds plaintext evidence, location, contact and tag data. Keep credentials and database files outside synchronized folders for real use. Back up privately and define retention before collecting any real data.

Before network exposure add verified enrollment, TLS, secure cookies, distributed throttling and upload budgets, audit and deletion policies, dependency review and abuse controls. This project has not undergone a production security audit.

## Scope and privacy

Authorization combines a valid session, accepted membership, active organization and role. Staff assignments restrict report access to the exact selected place. Guests can only search public summaries and use personal drop-off links. Public text fields reject common phone and email formats, but free text can still disclose information. Keep contacts, storage locations, personal identifiers and proof out of all discoverable fields. Public pins are rounded to two decimal places. Browser speech recognition may send audio to the browser provider. Use text for sensitive material.

Per-process limits cover login, registration, claims and evidence exchanges. A restart clears them. Platform administrators see the blocked request count, suspensions and moderation events. Security reviews must also consider log retention, local laws, backups, staff access and abuse detection. Membership invites target existing accounts. No verified mailbox or automated guest reporting is provided.

Password recovery requires a trusted local operator and in-person identity verification. The reset tool prompts without echo, hashes the password, deletes active sessions and records an audit event. Keep operator database access restricted. Optional email uses a generic message with no claim or report details. Only send to independently verified recipients who opted in.

## Phase 3 findings, 29 December 2026

This was a defensive source review and isolated functional regression. Severity reflects potential impact if exposed beyond the local demo.

| Severity | Finding and treatment |
|---|---|
| High, corrected | Assigned staff checks previously covered only the found report on submission. Both linked reports must now be within assignment. Listing and additional evidence check current assignment after reassignment. The regression checks denied access across branches and organizations. Review historical inbox retention separately when a role changes. |
| High, open for network deployment | Unverified account ownership, local HTTP cookies without Secure, and plaintext private evidence are unsuitable for an externally exposed service. Require verified enrollment, TLS, protected storage, retention and administrator review before collecting real data. Individual users share one workspace. |
| Medium, mitigated | Report creation and edits share 20 writes per user per minute. Password changes allow five attempts per minute. These in-memory controls limit inference and hashing work after parsing. They do not bound multipart parsing, aggregate traffic or multi-worker load. Add shared quotas, storage limits and perimeter controls. |
| Medium, mitigated | SQLAlchemy now hides bound parameters in engine diagnostics. Database connection, interface and pool failures return a generic 503. Do not blindly retry uncertain writes. Database-side logs and proxy logs still need review. Disable access logging for QR paths and redact exception details throughout the stack. |
| Medium, open | QR URLs convey authority to notify. Protect against sharing and history leakage. Administrative custody QR access additionally requires authorization. Validate safe messaging and handle abuse reports before wider use. |
| Medium, open | Broad Python dependency ranges and missing reproducible frontend installation in this checkout need clean-machine installation and dependency review. No CVE scan or penetration-test certification is claimed. |

The review covered Argon2, HS256 with expiry and server-side session IDs, membership and platform dependencies, ownership checks, organization filters, same-origin write headers, disabled cross-origin access, validation and response redaction. Reviewed report filters use SQLAlchemy expressions and autoescaped text, and pgvector SQL uses bound values. No direct user string interpolation into SQL was identified in these paths. This is a scoped review. The test suite checks invalid images, size and pixel budgets, streamed request limits, session invalidation, rejection of unauthorized access, private report visibility and cross-organization consent. Keep environment files, database archives, photos and cached models out of Git.
