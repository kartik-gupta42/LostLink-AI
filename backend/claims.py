from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select, or_, func
from sqlalchemy.exc import IntegrityError

from auth import Actor, Admin, DB, Form
from reports import notify
from schema_v1 import Claim, Report, User

router = APIRouter()


class Proof(Form):
    found: int
    lost: int | None = None
    evidence: str = Field(min_length=12, max_length=1000)


class Decision(Form):
    action: Literal["approve", "reject", "handover"]
    note: str = Field(min_length=5, max_length=300)


def lock_reports(db, found, lost):
    ids = [found] if lost is None else [found, lost]
    rows = db.scalars(select(Report).where(Report.id.in_(ids)).order_by(Report.id)
                      .with_for_update().execution_options(populate_existing=True))
    items = {r.id: r for r in rows}
    if len(items) != len(ids) or items[found].kind != "found" or (
            lost is not None and items[lost].kind != "lost"):
        raise HTTPException(404, "Check report IDs")
    return items


@router.post("/claims", status_code=201)
def claim(data: Proof, db: DB, user: Actor):
    items = lock_reports(db, data.found, data.lost)
    if items[data.found].author == user.id or (
            data.lost is not None and items[data.lost].author != user.id):
        raise HTTPException(403, "You cannot claim these reports")
    if any(r.status != "open" for r in items.values()):
        raise HTTPException(409, "Report unavailable")
    entry = Claim(**data.model_dump(), claimant=user.id)

    for uid in db.scalars(select(User.id).where(User.admin.is_(True))):
        notify(db, uid, f"New claim for report #{data.found}")
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "You already submitted a claim")
    return {"id": entry.id}


@router.get("/claims")
def list_claims(db: DB, user: Actor):
    query = select(Claim).order_by(Claim.id.desc())
    if not user.admin:
        query = query.where(Claim.claimant == user.id)
    result = []
    for c in db.scalars(query):
        item = db.get(Report, c.found)
        row = dict(id=c.id, title=item.title, found=c.found, lost=c.lost, status=c.status,
                   note=c.note, created=c.created, handed_at=c.handed_at, receipt=c.receipt)
        if user.admin and user.id not in (c.claimant, item.author):
            row.update(evidence=c.evidence, check=item.secret,
                       lost_check=db.get(Report, c.lost).secret if c.lost else None,
                       claimant=db.get(User, c.claimant).email, finder=db.get(User, item.author).email,
                       reviewer=c.reviewer, reviewed=c.reviewed, handed_by=c.handed_by)
        result.append(row)
    return result


@router.post("/claims/{cid}/decision")
def decide(cid: int, data: Decision, db: DB, user: Admin):
    c = db.get(Claim, cid)
    if not c:
        raise HTTPException(404, "Unknown claim")
    items = lock_reports(db, c.found, c.lost)
    db.refresh(c, with_for_update=True)
    item = items[c.found]
    if user.id in (c.claimant, item.author):
        raise HTTPException(403, "Independent review required")
    now = datetime.now(timezone.utc)
    if data.action == "handover":
        if c.status != "approved" or any(r.status != "reserved" for r in items.values()):
            raise HTTPException(409, "Approval required")
        c.status, c.handed_at, c.handed_by, c.receipt = "completed", now, user.id, data.note
        for r in items.values():
            r.status = "recovered"
    else:
        if c.status != "pending" or any(r.status != "open" for r in items.values()):
            raise HTTPException(409, "Claim is no longer pending")
        c.reviewer, c.reviewed, c.note = user.id, now, data.note
        c.status = "rejected"
        if data.action == "approve":
            c.status = "approved"
            for r in items.values():
                r.status = "reserved"
            condition = Claim.found == c.found
            if c.lost is not None:
                condition = or_(condition, Claim.lost == c.lost)
            rivals = db.scalars(select(Claim).where(condition, Claim.id != cid,
                                Claim.status == "pending").order_by(Claim.id).with_for_update()
                                .execution_options(populate_existing=True))
            for rival in rivals:
                rival.status, rival.note = "rejected", "Another claim was approved"
                rival.reviewer, rival.reviewed = user.id, now
                notify(db, rival.claimant, f"Claim #{rival.id} closed · {rival.note}")
    for uid in (c.claimant, item.author):
        notify(db, uid, f"{item.title} · claim #{cid} {c.status}")
    db.commit()
    return {"status": c.status}


@router.get("/analytics")
def analytics(db: DB, user: Admin):
    def counts(model):
        return dict(db.execute(select(model.status, func.count()).group_by(model.status)).all())
    return dict(reports=counts(Report), claims=counts(Claim),
                categories=[dict(category=k, reports=n) for k, n in db.execute(
                    select(Report.category, func.count()).group_by(Report.category))])


