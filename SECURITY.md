# Local demonstration boundaries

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
