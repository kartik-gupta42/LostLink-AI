from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, UploadFile, Form as FieldData, Response
from pydantic import Field, ValidationError, model_validator
from sqlalchemy import select, or_

from auth import Actor, DB, Form
from matching import ALERT_THRESHOLD, clean_photo, encode, compare, vector_available
from schema_v1 import Report, Notice, Claim

router = APIRouter()


class Details(Form):
    kind: Literal["lost", "found"]
    title: str = Field(min_length=3, max_length=90)
    category: str = Field(min_length=2, max_length=40)
    description: str = Field(min_length=5, max_length=800)
    location: str = Field(min_length=2, max_length=100)
    secret: str = Field(min_length=8, max_length=500)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)
    day: date

    @model_validator(mode="after")
    def validate_details(self):
        if (self.lat is None) != (self.lng is None) or self.day > date.today():
            raise ValueError("Check coordinates and event date")
        return self


def public(report, user):
    keys = ("id", "kind", "title", "category", "description", "location", "lat",
            "lng", "day", "status")
    return dict(**{k: getattr(report, k) for k in keys}, mine=report.author == user.id,
                photo=f"/api/reports/{report.id}/photo" if report.photo else None)


def notify(db, recipient, message):
    db.add(Notice(recipient=recipient, message=message))


def candidates(db, report):
    others = db.scalars(select(Report).where(
        Report.author != report.author, Report.kind != report.kind, Report.status == "open"))
    pg = vector_available(db)
    pairs = [(other, compare(db, report, other, pg)) for other in others]
    return sorted(pairs, key=lambda pair: (-pair[1]["score"], pair[0].id))


@router.post("/reports", status_code=201)
def create(db: DB, user: Actor, details: str = FieldData(), photo: UploadFile | None = None):
    data = parse_details(details)
    raw = photo.file.read(5242881) if photo else None
    item = Report(**data.model_dump(), author=user.id, photo=clean_photo(raw))
    item.features = encode(item)
    db.add(item)
    db.flush()
    for other, result in candidates(db, item)[:5]:
        if result["score"] >= ALERT_THRESHOLD:
            for owner, target in [(other.author, other), (user.id, item)]:
                notify(db, owner, f"Possible match for {target.title} - {result['score']}% similarity")
    db.commit()
    return public(item, user)


def parse_details(details):
    try:
        return Details.model_validate_json(details)
    except ValidationError as exc:
        error = exc.errors()[0]
        raise HTTPException(422, " ".join(map(str, error["loc"])) + " " + error["msg"])


def editable(db, user, rid, lock=False):
    query = select(Report).where(Report.id == rid, Report.author == user.id)
    report = db.scalar(query.with_for_update() if lock else query)
    if not report:
        raise HTTPException(404, "Report unavailable")
    if report.status != "open":
        raise HTTPException(409, "Only open reports can be changed")
    if db.scalar(select(Claim.id).where(
            or_(Claim.found == rid, Claim.lost == rid), Claim.status.in_(["pending", "approved"]))):
        raise HTTPException(409, "This report has an active claim. Please wait for review.")
    return report


@router.get("/reports/{rid}/edit")
def edit_details(rid: int, db: DB, user: Actor):
    item = editable(db, user, rid)
    return dict(**public(item, user), secret=item.secret)


@router.put("/reports/{rid}")
def update_report(rid: int, db: DB, user: Actor, details: str = FieldData(),
                  photo: UploadFile | None = None, remove_photo: bool = FieldData(False)):
    data = parse_details(details)
    item = editable(db, user, rid, lock=True)
    if data.kind != item.kind:
        raise HTTPException(409, "Report type cannot change")
    if photo and remove_photo:
        raise HTTPException(422, "Choose either replacement or removal")
    if photo:
        item.photo = clean_photo(photo.file.read(5242881))
    elif remove_photo:
        item.photo = None
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    item.features = encode(item)
    db.commit()
    return public(item, user)


@router.post("/reports/{rid}/withdraw")
def withdraw(rid: int, db: DB, user: Actor):
    item = editable(db, user, rid, lock=True)
    item.status = "withdrawn"
    db.commit()
    return public(item, user)


@router.get("/reports")
def reports(db: DB, user: Actor):
    return [public(r, user) for r in db.scalars(select(Report).where(
        (Report.status == "open") | (Report.author == user.id)).order_by(Report.id.desc()))]


@router.get("/reports/{rid}/photo")
def photo(rid: int, db: DB, user: Actor):
    r = db.get(Report, rid)
    if not r or not r.photo or (r.status != "open" and r.author != user.id and not user.admin):
        raise HTTPException(404, "Image unavailable")
    return Response(r.photo, media_type="image/jpeg")


@router.get("/reports/{rid}/matches")
def matches(rid: int, db: DB, user: Actor):
    r = db.get(Report, rid)
    if not r or r.author != user.id or r.status != "open":
        raise HTTPException(404, "Open report required")
    return [dict(**public(other, user), **result) for other, result in candidates(db, r)[:10]]


@router.get("/notices")
def inbox(db: DB, user: Actor):
    return [dict(id=n.id, message=n.message, seen=n.seen, created=n.created)
            for n in db.scalars(select(Notice).where(Notice.recipient == user.id)
                                .order_by(Notice.id.desc()))]


@router.post("/notices/read")
def read(db: DB, user: Actor):
    db.query(Notice).filter_by(recipient=user.id).update({"seen": True})
    db.commit()
    return {"ok": True}

