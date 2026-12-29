import os
import secrets
from limits import throttle
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select, or_, func
from sqlalchemy.orm import defer

from auth import DB, Actor, Admin, Form, claim_in_scope
from matching import compare, vector_available, decisions
from models import Report, Claim
from organizations_schema import Custody, Duplicate
from organizations import audit
from passports import qr_png
from reports import notify, public

router = APIRouter()


class Note(Form):
    note: str = Field(min_length=5, max_length=500)


class Transfer(Note):
    status: Literal["accepted", "stored", "transferred"]


def authorized(user):
    if not user.is_admin and user.role != "staff":
        raise HTTPException(403, "Staff access required")


def accessible(user):
    authorized(user)
    scope = (Report.org_id == user.org_id) & (Report.visibility != "private")
    if user.role == "staff" and user.assignment:
        scope = scope & (Report.place_id == user.assignment)
    return scope


def item(db, user, rid, lock=False):
    query = select(Report).where(accessible(user), Report.id == rid)
    result = db.scalar(query.with_for_update() if lock else query)
    if not result:
        raise HTTPException(404, "Report unavailable")
    return result


@router.get("/operations")
def operations(db: DB, user: Actor, offset: int = 0):
    rows = db.scalars(
        select(Report)
        .where(
            accessible(user),
            Report.status.in_(["open", "reserved", "hidden", "recovered"]),
        )
        .options(defer(Report.features), defer(Report.secret))
        .order_by(Report.id.desc())
        .offset(max(0, offset))
        .limit(50)
    )
    return [dict(**public(r, user), tagged=bool(r.tag)) for r in rows]


@router.post("/operations/{rid}/custody")
def custody(rid: int, data: Transfer, db: DB, user: Actor):
    r = item(db, user, rid, True)
    if (
        r.kind != "found"
        or r.status not in ("open", "reserved")
        or (data.status == "accepted") == bool(r.tag)
    ):
        raise HTTPException(
            409, "Accept an open found item once before updating its custody"
        )
    if not r.tag:
        r.tag = secrets.token_urlsafe(24)
    r.custody = data.status
    db.add(
        Custody(
            org_id=user.org_id,
            report_id=rid,
            actor=user.id,
            status=data.status,
            detail=data.note,
        )
    )
    audit(db, user, "custody." + data.status, rid)
    notify(db, r.author, f"Item #{rid} · {data.status}")
    db.commit()
    return {"id": rid, "status": r.custody}


@router.get("/operations/{rid}/qr")
def tag(rid: int, db: DB, user: Actor):
    r = item(db, user, rid)
    if not r.tag:
        raise HTTPException(404, "Item not tagged")
    return qr_png(
        os.getenv("WEB_URL", "http://localhost:5177").rstrip("/")
        + f"/custody/{r.org_id}/{r.tag}"
    )


@router.get("/custody/{token}")
def lookup(token: str, db: DB, user: Actor):
    r = db.scalar(select(Report).where(accessible(user), Report.tag == token))
    if not r:
        raise HTTPException(404, "Unknown custody tag")
    return history(r.id, db, user)


@router.get("/operations/{rid}/history")
def history(rid: int, db: DB, user: Actor):
    r = item(db, user, rid)
    events = db.scalars(
        select(Custody)
        .where(Custody.org_id == user.org_id, Custody.report_id == rid)
        .order_by(Custody.id)
    )
    return dict(
        id=rid,
        title=r.title,
        status=r.custody,
        events=[
            dict(actor=e.actor, status=e.status, detail=e.detail, created=e.created)
            for e in events
        ],
    )


@router.post("/claims/{cid}/evidence")
def evidence(cid: int, data: Note, db: DB, user: Actor):
    throttle.check(("evidence", user.id, cid), 5)
    c = db.scalar(
        select(Claim)
        .where(Claim.id == cid, Claim.org_id == user.org_id)
        .with_for_update()
    )
    if not c or c.status != "pending" or not claim_in_scope(db, c):
        raise HTTPException(404, "Pending claim required")
    if c.claimant == user.id and c.request and not c.supplement:
        c.supplement = data.note
        notify(db, c.reviewer, f"New evidence on claim #{cid}")
        audit(db, user, "claim.answered", cid)
    elif (
        user.is_admin
        and user.id not in (c.claimant, db.get(Report, c.found).author)
        and not c.request
    ):
        c.request = data.note
        c.reviewer = user.id
        notify(db, c.claimant, f"Additional evidence requested for claim #{cid}")
        audit(db, user, "claim.requested", cid)
    else:
        raise HTTPException(403, "Evidence action unavailable")
    db.commit()
    return {"ok": True}


def unencumbered(db, r):
    if r.tag or db.scalar(
        select(Claim.id).where(
            Claim.org_id == r.org_id,
            or_(Claim.found == r.id, Claim.lost == r.id),
            Claim.status.in_(["pending", "approved"]),
        )
    ):
        raise HTTPException(409, "Item in custody or under review")


@router.post("/operations/{rid}/moderate")
def moderate(rid: int, action: Literal["hide", "restore"], db: DB, user: Admin):
    r = item(db, user, rid, True)
    if r.status != ("open" if action == "hide" else "hidden"):
        raise HTTPException(409, "Status changed")
    unencumbered(db, r)
    r.status = "hidden" if action == "hide" else "open"
    audit(db, user, "moderation." + r.status, rid)
    notify(db, r.author, f"Report #{rid} is {r.status}")
    db.commit()
    return {"status": r.status}


@router.get("/operations/{rid}/similar")
def similar(rid: int, db: DB, user: Admin, duplicates: bool = True):
    r = item(db, user, rid)
    rows = db.scalars(
        select(Report)
        .where(
            accessible(user),
            Report.status == "open",
            Report.id != rid,
            Report.kind == r.kind if duplicates else Report.kind != r.kind,
        )
        .options(defer(Report.photo))
    )
    reviewed = set(
        db.execute(
            select(Duplicate.primary_id, Duplicate.other_id).where(
                Duplicate.org_id == user.org_id
            )
        ).all()
    )
    pg = vector_available(db)
    ranked = [
        (b, compare(db, r, b, pg))
        for b in rows
        if abs((b.day - r.day).days) <= user.org.window
        and (min(rid, b.id), max(rid, b.id)) not in reviewed
        and (duplicates or b.author != r.author)
    ]
    ranked.sort(key=lambda pair: (-pair[1]["score"], pair[0].id))
    pairs = ranked[:10] if duplicates else decisions(ranked[:10])
    return [
        dict(
            id=b.id,
            title=b.title,
            day=b.day,
            category=b.category,
            **{k: v for k, v in result.items() if k != "checks"},
        )
        for b, result in pairs
    ]


@router.post("/operations/{rid}/duplicates/{other}")
def resolve(
    rid: int, other: int, action: Literal["merge", "dismiss"], db: DB, user: Admin
):
    first, second = sorted((rid, other))
    a, b = [item(db, user, i, True) for i in (first, second)]
    if (
        first == second
        or a.kind != b.kind
        or a.status != "open"
        or b.status != "open"
        or db.scalar(
            select(Duplicate.id).where(
                Duplicate.primary_id == first, Duplicate.other_id == second
            )
        )
    ):
        raise HTTPException(409, "Pair unavailable")
    if action == "merge":
        for r in (a, b):
            unencumbered(db, r)
        b.status, b.merged_into = "merged", a.id
        notify(db, b.author, f"Report #{b.id} merged into #{a.id}")
    db.add(
        Duplicate(org_id=user.org_id, primary_id=first, other_id=second, action=action)
    )
    audit(db, user, "duplicate." + action, second)
    db.commit()
    return {"canonical": first, "action": action}
