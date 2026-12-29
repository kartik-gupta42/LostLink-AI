# Architecture

## Access and recovery extensions

Session validation checks the global account first. Workspace resolution then verifies the organization, accepted membership, suspension status and applicable staff assignment. Administration uses separate platform and workspace dependencies. The governance module calculates report cohorts and summarizes notice traffic without returning ownership evidence. The UI groups authorized notices by read status. EventSource invalidations refresh data, with a visible-tab 30-second polling fallback.

The demo launcher uses a dedicated local database, fresh signing key, disabled SMTP and a loopback-only Python socket guard. See [the academic report](docs/REPORT.md) for architecture, ER, use-case and data-flow diagrams.

The React Router single-page app uses a Vite same-origin proxy for /api. Axios sends a client header for writes. The UI refreshes session data and notices every 30 seconds and after mutations. Leaflet loads map tiles on demand. Recharts renders administrator counts.

FastAPI mounts seven routers. auth.py checks the JWT against the session table and reads the current role from PostgreSQL. reports.py validates multipart reports and calls matching.py. claims.py owns decisions and analytics. passports.py generates QR PNGs and accepts anonymous drop-off messages.

SQLAlchemy creates a request-scoped session. Each mutation commits its record changes and in-app notices together. Admin review acquires report row locks in ID order and refreshes the claim before checking its state. PostgreSQL partial unique indexes provide a second guard against competing approvals.

The synchronous matcher scans eligible candidate embeddings within a date window. It defers photo bytes during comparison. For larger collections, split media storage from metadata, paginate browsing, prefilter embeddings using indexed typed vector columns, batch comparisons and move inference into a worker. Notice changes arrive through authenticated server-sent events. The server checks the latest scoped notice ID every two seconds, revalidates access and ends each stream after about five minutes. Visible tabs also refresh every 30 seconds. Hidden tabs release their event stream and timer, then refresh when visible again. Optional operator-triggered SMTP digests are separate.

## Workspace boundaries

A global account can have several accepted memberships. The client remembers a workspace per tab and sends X-Organization. The scoped dependency resolves the current role from memberships on each request. Missing or inactive membership and conflicting workspace selectors fail. Identity-level routes handle invitations and organization applications. Platform routes require a separate platform flag. That flag cannot open private claim reviews.

Owners configure the organization and assign roles. Admins manage locations, review disputes and moderate reports. Staff can manage custody and may be restricted to a specific place. A place has a tenant-checked optional parent and a free-form type, so Terminal → Security desk and Campus → Building → Floor both work. Search expands a parent into its descendants. Staff assignments use the exact node.

The public endpoint has its own response projection. The only shared matching path requires bilateral opt-in. Claims and transfers stay in one workspace. A personal QR link accepts a drop-off message. A custody QR link opens an authenticated event history.
