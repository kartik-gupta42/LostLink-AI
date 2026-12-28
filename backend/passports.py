import os
import secrets
from datetime import datetime, timezone

import cv2
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import select

from auth import Actor, DB, Form
from reports import notify
from schema_v1 import Passport

router = APIRouter()


class Label(Form):
    label: str = Field(min_length=2, max_length=60)


class Sighting(Form):
    location: str = Field(min_length=3, max_length=150)


@router.post("/passports", status_code=201)
def issue(data: Label, db: DB, user: Actor):
    p = Passport(owner=user.id, label=data.label, token=secrets.token_urlsafe(24))
    db.add(p)
    db.commit()
    return {"id": p.id}


@router.get("/passports")
def passports(db: DB, user: Actor):
    return [dict(id=p.id, label=p.label, path="/return/" + p.token)
            for p in db.scalars(select(Passport).where(Passport.owner == user.id))]


def owned(db, user, pid):
    p = db.get(Passport, pid)
    if not p or p.owner != user.id:
        raise HTTPException(404, "Unknown passport")
    return p


@router.delete("/passports/{pid}")
def revoke(pid: int, db: DB, user: Actor):
    db.delete(owned(db, user, pid))
    db.commit()
    return {"ok": True}


@router.get("/passports/{pid}/qr")
def qr(pid: int, db: DB, user: Actor):
    p = owned(db, user, pid)
    base = os.getenv("WEB_URL", "http://localhost:5177").rstrip("/")
    code = cv2.QRCodeEncoder_create().encode(base + "/return/" + p.token)
    code = cv2.copyMakeBorder(code, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    code = cv2.resize(code, None, fx=9, fy=9, interpolation=cv2.INTER_NEAREST)
    return Response(cv2.imencode(".png", code)[1].tobytes(), media_type="image/png")


@router.post("/return/{token}")
def ping(token: str, data: Sighting, db: DB):
    p = db.scalar(select(Passport).where(Passport.token == token).with_for_update())
    if not p:
        raise HTTPException(404, "Invalid or revoked tag")
    now = datetime.now(timezone.utc)
    previous = p.last_ping
    if previous and previous.tzinfo is None:  # SQLite drops the UTC offset
        previous = previous.replace(tzinfo=timezone.utc)
    if previous and (now - previous).total_seconds() < 60:
        raise HTTPException(429, "Recently sent. Please wait one minute.")
    p.last_ping = now
    notify(db, p.owner, f"QR scan · {p.label} · finder reports {data.location}")
    db.commit()
    return {"ok": True}



