"""Workspace moderation and aggregate reporting. No ownership evidence is returned."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, func
from access import Complaint, LoginSession
from auth import Actor, Admin, DB, Platform
from models import Claim, Notice, Report, User
from organizations import alert, audit
from organizations_schema import Member, Organization, Place
from limits import throttle

router = APIRouter()
State = Literal["active", "suspended"]


@router.get("/accounts")
def accounts(db: DB, user: Platform):
    return [dict(row) for row in db.execute(
        select(User.id, User.name, User.suspended, User.platform).order_by(User.id)
    ).mappings()]


@router.post("/accounts/{uid}/{state}")
def account_status(uid: int, state: State, db: DB, user: Platform):
    target = db.get(User, uid, with_for_update=True)
    if not target or target.platform:
        raise HTTPException(403, "Protected or unavailable account")
    if target.suspended != (state == "suspended"):
        target.suspended = state == "suspended"
        if target.suspended:
            db.execute(delete(LoginSession).where(LoginSession.user_id == uid))
        audit(db, user, "account." + state, uid, 2)
        db.commit()
    return {"ok": True}


@router.post("/members/{uid}/{state}")
def membership_status(uid: int, state: State, db: DB, user: Admin):
    target = db.get(Member, (user.org_id, uid), with_for_update=True)
    if (not target or target.role == "owner" or uid == user.id
            or (target.role == "admin" and user.role != "owner")):
        raise HTTPException(403, "Protected or unavailable membership")
    if target.suspended != (state == "suspended"):
        target.suspended = state == "suspended"
        audit(db, user, "membership." + state, uid)
        db.commit()
    return {"ok": True}


@router.post("/complaints/{rid}")
def flag(rid: int, reason: Literal["spam", "suspicious", "privacy", "duplicate"],
         db: DB, user: Actor):
    throttle.check(("flag", user.id), 15)
    report = db.scalar(select(Report.id).where(
        Report.id == rid, Report.org_id == user.org_id, Report.author != user.id,
        Report.visibility != "private", Report.status == "open"
    ).with_for_update())
    if not report:
        raise HTTPException(404, "Report unavailable")
    if not db.get(Complaint, (rid, user.id)):
        db.add(Complaint(report_id=rid, author=user.id, org_id=user.org_id, reason=reason))
        audit(db, user, "complaint.opened", rid)
        for reviewer in db.scalars(select(Member.user_id).where(
            Member.org_id == user.org_id, Member.accepted, ~Member.suspended,
            Member.role.in_(["owner", "admin"]), Member.user_id != user.id
        )):
            alert(db, user.org_id, reviewer, "New complaint in Organizations.")
        db.commit()
    return {"ok": True}


@router.get("/complaints")
def queue(db: DB, user: Admin):
    return [dict(report=c.report_id, author=c.author, reason=c.reason)
            for c in db.scalars(select(Complaint).where(
                Complaint.org_id == user.org_id, Complaint.status == "pending"
            ).order_by(Complaint.report_id, Complaint.author))]


@router.post("/complaints/{rid}/{uid}/{decision}")
def resolve(rid: int, uid: int, decision: Literal["reviewed", "dismissed"],
            db: DB, user: Admin):
    row = db.scalar(select(Complaint).where(
        Complaint.org_id == user.org_id, Complaint.report_id == rid,
        Complaint.author == uid, Complaint.status == "pending"
    ).with_for_update())
    if not row:
        raise HTTPException(404, "Complaint unavailable")
    row.status = decision
    audit(db, user, "complaint." + decision, rid)
    alert(db, user.org_id, uid, f"Complaint about report #{rid} {decision}.")
    db.commit()
    return {"ok": True}


def summary(db, oid, start, end):
    if start and end and end < start:
        raise HTTPException(422, "Choose an end date on or after the start date")
    # Follow a cohort by reported item day, including later handovers.
    filters = []
    if oid is not None:
        filters.append(Report.org_id == oid)
    if start:
        filters.append(Report.day >= start)
    if end:
        filters.append(Report.day <= end)
    names = {}
    parents = {}
    if oid is None:
        names.update(db.execute(select(Organization.id, Organization.name)).all())
    else:
        for place in db.scalars(select(Place).where(Place.org_id == oid)):
            names[place.id] = place.name
            parents[place.id] = place.parent

    def empty():
        return dict(lost=0, found=0, recovered=0, pending=0)

    total = empty()
    groups = {}
    def add(key, field, count):
        while parents.get(key):
            key = parents[key]
        row = groups.setdefault(key, dict(name=names.get(key, "Unassigned"), **empty()))
        row[field] += count
        total[field] += count

    group = Report.org_id if oid is None else Report.place_id
    for key, kind, count in db.execute(select(group, Report.kind, func.count())
            .where(*filters).group_by(group, Report.kind)):
        add(key, kind, count)
    hours = []
    for key, status, created, handed in db.execute(
        select(group, Claim.status, Report.created, Claim.handed_at)
        .join(Report, Report.id == Claim.found)
        .where(*filters, Claim.org_id == Report.org_id, Claim.status.in_(["pending","completed"]))
    ):
        add(key, "pending" if status == "pending" else "recovered", 1)
        if status == "completed" and created and handed:
            hours.append((handed-created).total_seconds()/3600)
    notices = select(func.count(Notice.id))
    if oid is not None:
        notices = notices.where(Notice.org_id == oid)
    day = func.substr(Notice.created.cast(__import__("sqlalchemy").String), 1, 10)
    if start:
        notices = notices.where(day >= start.isoformat())
    if end:
        notices = notices.where(day <= end.isoformat())
    return dict(**total, groups=list(groups.values()),
                recovery_percent=round(100*total["recovered"]/total["found"], 2) if total["found"] else None,
                mean_hours=round(sum(hours)/len(hours), 2) if hours else None,
                notices=db.scalar(notices),
                match_alerts=db.scalar(notices.where(Notice.message.startswith("Possible match"))),
                review_requests=db.scalar(notices.where(Notice.message.startswith("Manual review requested"))))


@router.get("/insights")
def insights(db: DB, user: Admin, start: date | None=None, end: date | None=None):
    return summary(db, user.org_id, start, end)


@router.get("/platform/insights")
def overview(db: DB, user: Platform, start: date | None=None, end: date | None=None):
    return summary(db, None, start, end)
