# Architecture

The React Router single-page app uses a Vite same-origin proxy for /api. Axios sends a client header for writes. The UI refreshes session data and notices every 30 seconds and after mutations. Leaflet loads map tiles on demand. Recharts renders administrator counts.

FastAPI mounts four routers. auth.py checks the JWT against the session table and reads the current role from PostgreSQL. reports.py validates multipart reports and calls matching.py. claims.py owns decisions and analytics. passports.py generates QR PNGs and accepts anonymous drop-off messages.

SQLAlchemy creates a request-scoped session. Each mutation commits its record changes and in-app notices together. Admin review acquires report row locks in ID order and refreshes the claim before checking its state. PostgreSQL partial unique indexes provide a second guard against competing approvals.

The synchronous matcher is intended for a small campus demonstration. It loads all eligible candidates, including photo data. For larger collections, split media storage from metadata, paginate browsing, prefilter embeddings using indexed typed vector columns, batch comparisons and move inference into a worker. The current polling client has no push or email service.
