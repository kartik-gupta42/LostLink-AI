# PostgreSQL schema

## Additive revisions

004 adds users.verified and mail_codes keyed by email and purpose with a digest, expiry and attempt count. 005 adds users.suspended and memberships.suspended with false defaults and complaints keyed by report_id and author with an indexed org_id. The service enforces complaint scope. Historical migrations remain unchanged. Restore an earlier backup into a separate database to investigate rollback. No downgrade that drops these records is provided.

Revision 001 creates five tables using the frozen definitions in backend/schema_v1.py. Keep that snapshot stable when writing later migrations.

| Table | Main fields | Relationships |
|---|---|---|
| users | id, name, unique lowercase email, password hash, admin | Parent for authors, reviewers and recipients |
| reports | kind, title, category, description, day, location, lat/lng, secret, JPEG bytes, JSON features, status | author → users |
| claims | evidence, status, decision note/time, receipt/time | found and optional lost → reports. claimant, reviewer and handed_by → users |
| notices | message, seen, created | recipient → users |
| passports | private label, unique random token, last_ping | owner → users |

Each claimant can submit once per found report. Unique partial indexes cover approved or completed claims for each linked report. Rejection leaves reports open. Approval reserves the linked reports and rejects other pending claims sharing either one. Handover changes both to recovered and records one completed claim. Count completed claims to measure handovers, since one handover may recover two report rows.

Use Alembic upgrade head to create the schema in an empty database. Downgrading 001 drops all five tables. Back up first. PostgreSQL vector support is optional and managed separately by the database administrator.

Revision 002 adds login_sessions with a random primary key, an indexed user_id foreign key and indexed UTC expiry. Raw JWTs are never stored. Old sessions without a session ID must sign in again. Logout deletes the session record and password changes invalidate all old sessions. The account owner can also terminate all sessions explicitly.

An open report can become withdrawn. Withdrawn reports stay in personal history and are excluded from public search, matching and claims. Edit and withdrawal lock the report and reject changes while an active claim exists.

## Revision 003

Back up the database before upgrading. This revision assumes all pre-existing rows belong to one institution. If that is false, reconcile the records before running the migration. LEGACY_ORG_NAME selects its name. Existing IDs and links remain intact. Users receive accepted memberships in organization 1 and keep their member or admin role there. Platform access starts disabled. New signups use organization 2, the shared Individual users workspace.

Organizations contain status, profile, logo and discovery policy. Memberships link organization and user with role, acceptance and optional place assignment. Places form a parent tree. Reports, claims, notices and passports gain indexed organization keys. Reports carry place, visibility, attributes, custody, a unique random tag and a soft merge reference. Claims support one additional evidence exchange. Custody events, duplicate reviews and audit events are scoped. Platform configuration controls organization registration and public discovery.

Tenant consistency across linked rows is checked in application queries. Direct SQL access bypasses those checks. Revision 003 blocks a destructive downgrade. Restore the pre-upgrade dump to a separate database and verify it with the previous application version before switching back. Reconcile later writes separately.
