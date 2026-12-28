from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import organizations, recovery, events
import auth
import claims
import passports
import reports

app = FastAPI(title="LostLink AI", version="1.0")


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.get("X-LostLink") != "1":
            return JSONResponse({"detail": "Missing client header"}, 403)
        if int(request.headers.get("content-length", "0")) > 6 * 1024 ** 2:
            return JSONResponse({"detail": "Request exceeds 6 MB"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


for module in (auth, organizations, reports, claims, passports, recovery, events):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health(db: auth.DB):
    from sqlalchemy import text
    db.execute(text("SELECT 1"))
    return {"database": "online", "pgvector": reports.vector_available(db)}
