"""Same-origin, authenticated server-sent notice invalidation."""

import asyncio
import time
from fastapi import APIRouter, Request, Cookie, HTTPException
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select, func
from db import Session
from auth import current, scoped
from models import Notice

router = APIRouter()


def revision(session, workspace):
    with Session() as db:
        user = scoped(db, current(db, session), workspace, None)
        return (
            db.scalar(
                select(func.max(Notice.id)).where(
                    Notice.org_id == workspace, Notice.recipient == user.id
                )
            )
            or 0
        )


@router.get("/events")
async def events(workspace: int, request: Request, session: str | None = Cookie(None)):
    value = await run_in_threadpool(revision, session, workspace)

    async def updates():
        last = value
        for n in range(150):
            if await request.is_disconnected():
                return
            try:
                new = await run_in_threadpool(revision, session, workspace)
            except HTTPException:
                yield "event: revoked\ndata: refresh\n\n"
                return
            if new != last:
                yield f"data: {new}\n\n"
                last = new
            elif n % 6 == 0:
                yield ": connected\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(updates(), media_type="text/event-stream")
