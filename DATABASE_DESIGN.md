# PostgreSQL schema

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
