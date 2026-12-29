from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from starlette.concurrency import run_in_threadpool
from matching import inference_status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import OperationalError, InterfaceError, TimeoutError as PoolTimeout

import organizations, recovery, events
import auth
import claims
import passports
import reports


@asynccontextmanager
async def lifespan(app):
    # Warm both encoders once before accepting writes. Health reads never run inference.
    app.state.matching = await run_in_threadpool(inference_status)
    yield


app = FastAPI(title="LostLink AI", version="1.0", lifespan=lifespan)


BODY_LIMIT = 6 * 1024**2


class LimitBody:
    """Bound data consumed by parsers even when no length is declared."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        consumed = 0

        async def bounded():
            nonlocal consumed
            message = await receive()
            if message["type"] == "http.request":
                consumed += len(message.get("body", b""))
                if consumed > BODY_LIMIT:
                    raise HTTPException(413, "Request exceeds 6 MB")
            return message

        await self.app(scope, bounded, send)


app.add_middleware(LimitBody)


@app.exception_handler(OperationalError)
@app.exception_handler(InterfaceError)
@app.exception_handler(PoolTimeout)
async def database_unavailable(request, exc):
    # A failed commit may have an unknown outcome. Do not replay writes here.
    return JSONResponse({"detail": "Database unavailable. Check status before retrying."}, 503)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Never reflect submitted passwords, private clues or raw request bodies.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]}, 422
    )


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.get("X-LostLink") != "1":
            return JSONResponse({"detail": "Missing client header"}, 403)
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 12:
            return JSONResponse({"detail": "Invalid content length"}, 400)
        if int(length) > BODY_LIMIT:
            return JSONResponse({"detail": "Request exceeds 6 MB"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


import governance

for module in (governance, auth, organizations, reports, claims, passports, recovery, events):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health(db: auth.DB):
    from sqlalchemy import text

    db.execute(text("SELECT 1"))
    return {
        "database": "online",
        "pgvector": reports.vector_available(db),
        "matching": getattr(app.state, "matching", {"status": "not checked"}),
    }
