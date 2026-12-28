# Local demonstration boundaries

Use synthetic records only. Registration accepts ordinary email addresses without proving university membership. Anyone registered can browse open descriptions and photos. Staff must independently verify a claimant and physical possession before recording pickup. Never include credentials or government identifiers in proof.

- Argon2 hashes passwords. JWTs expire after four hours and use a required server-side signing secret. Roles are loaded from the database. Only the local CLI grants admin access.
- Cookies use HttpOnly, SameSite Strict and /api scope. Writes require a custom header. No cross-origin access is configured. Local HTTP lacks transport protection. Logout deletes the session record and clears the cookie. Password changes revoke all existing sessions and create a new session for the current browser.
- The application limits images to 5 MiB and 16 megapixels and re-encodes them without EXIF. The declared request size guard does not cap chunked traffic. Keep the server on loopback.
- Report verification details and evidence are excluded from open listings. Independent administrators can see private checks and email addresses. Decision notes and receipts are shared with claimants.
- QR tokens are bearer links. Revocation disables future scans. Finder messages are unverified. API logs should omit token paths.
- The database holds plaintext evidence, location, contact and tag data. Keep credentials and database files outside synchronized folders for real use. Back up privately and define retention before collecting any real data.

Before network exposure add verified enrollment, TLS, secure cookies, login and upload throttling, audit and deletion policies, dependency review and abuse controls. This project has not undergone a production security audit.
