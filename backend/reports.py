from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, UploadFile, Form as FieldData, Response
from pydantic import Field, ValidationError, model_validator
from sqlalchemy import select, or_

from auth import Actor, DB, Form
from limits import throttle
from matching import decisions, clean_photo, encode, compare, vector_available
from models import Report, Notice, Claim, User
from organizations_schema import Organization, Place, PlatformConfig, Member
from organizations import audit, place, check_public_fields
from sqlalchemy.orm import defer
from sqlalchemy import func, and_
from fastapi import Query

router = APIRouter()


class Details(Form):
    kind: Literal["lost", "found"]
    title: str = Field(min_length=3, max_length=90)
    category: str = Field(min_length=2, max_length=40)
    description: str = Field(min_length=5, max_length=800)
    location: str = Field(min_length=2, max_length=100)
    secret: str = Field("", max_length=500)
    brand: str = Field("", max_length=80)
    colour: str = Field("", max_length=50)
    distinctive: str = Field("", max_length=240)
    contact: Literal["in-app", "staff"] = "in-app"
    visibility: Literal["organization", "public", "private"] = "organization"
    place_id: int | None = None
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)
    day: date

    @model_validator(mode="after")
    def validate_details(self):
        if self.visibility == "public":
            check_public_fields(self.category, self.brand, self.colour)
        if (self.lat is None) != (self.lng is None) or self.day > date.today():
            raise ValueError("Check coordinates and event date")
        if self.lat is not None:
            self.lat, self.lng = round(self.lat, 3), round(self.lng, 3)
        return self


def check_details(db, user, data):
    place(db, user.org_id, data.place_id)
    if data.visibility == "public" and not user.org.public:
        raise HTTPException(403, "Public reporting is disabled")
    if user.role == "staff" and user.assignment and data.place_id != user.assignment:
        raise HTTPException(403, "Use your assigned location")


def public(report, user, organization=None):
    keys = (
        "id",
        "kind",
        "title",
        "category",
        "description",
        "location",
        "lat",
        "lng",
        "day",
        "status",
    )
    if not user or user.org_id != report.org_id:
        return dict(
            id=report.id,
            org_id=report.org_id,
            kind=report.kind,
            category=report.category,
            title=report.category,
            day=report.day,
            colour=report.colour,
            brand=report.brand,
            status=report.status,
            external=True,
            organization=organization.name if organization else "",
            city=organization.profile.get("city", "") if organization else "",
            lat=round(report.lat, 2) if report.lat is not None else None,
            lng=round(report.lng, 2) if report.lng is not None else None,
        )
    keys += (
        "brand",
        "colour",
        "distinctive",
        "visibility",
        "place_id",
        "org_id",
        "custody",
        "contact",
    )
    return dict(
        **{k: getattr(report, k) for k in keys},
        mine=report.author == user.id,
        photo=f"/api/reports/{report.id}/photo?workspace={report.org_id}"
        if report.photo
        else None,
    )


def notify(db, recipient, message, oid=None):
    db.add(Notice(org_id=oid or db.info["org"], recipient=recipient, message=message))


def candidates(db, report):
    org = db.get(Organization, report.org_id)
    scope = Report.org_id == report.org_id
    if (
        report.visibility == "public"
        and org.public
        and org.share
        and db.get(PlatformConfig, 1).public_search
    ):
        scope = or_(
            scope,
            and_(
                Report.visibility == "public",
                Organization.public,
                Organization.share,
                Organization.status == "active",
            ),
        )
    query = (
        select(Report, Organization.window)
        .join(Organization, Organization.id == Report.org_id)
        .where(
            scope,
            Report.visibility != "private",
            Report.author != report.author,
            Report.kind != report.kind,
            Report.status == "open",
            Report.day.between(
                report.day
                - timedelta(days=min(org.window, report.day.toordinal() - 1)),
                report.day + timedelta(days=org.window),
            ),
        )
        .options(defer(Report.photo))
    )
    if db.info.get("assigned"):
        query = query.where(Report.place_id == db.info["assigned"])
    others = [
        r for r, window in db.execute(query) if abs((report.day - r.day).days) <= window
    ]
    pg = vector_available(db)
    pairs = [(other, compare(db, report, other, pg)) for other in others]
    pairs.sort(key=lambda pair: (-pair[1]["score"], pair[0].id))
    ranked = list(decisions(pairs[:10]))
    if report.visibility == "private":
        for _, result in ranked:
            if result["decision"] == "strong":
                result.update(
                    decision="uncertain",
                    manual_review_only=True,
                    decision_reason="Private report. Only you can review this suggestion.",
                )
    return ranked


def repeated_submission(db, item):
    # Serialize simultaneous same-author submissions before checking open copies.
    db.scalar(
        select(User.id).where(User.id == item.author).with_for_update(key_share=True)
    )
    fields = (
        "org_id",
        "author",
        "kind",
        "day",
        "visibility",
        "place_id",
        "title",
        "category",
        "description",
        "location",
        "lat",
        "lng",
        "brand",
        "colour",
        "distinctive",
        "photo",
        "contact",
    )
    return (
        db.scalar(
            select(Report.id)
            .where(
                Report.id != item.id,
                Report.status == "open",
                *(getattr(Report, key) == getattr(item, key) for key in fields),
            )
            .limit(1)
        )
        is not None
    )


def notify_matches(db, item, ranked):
    # One alert per recipient and workspace for this submission, best score first.
    sent = set()
    review = False
    for other, result in ranked:
        if result["decision"] == "uncertain" and other.org_id == item.org_id:
            review = True
        if result["decision"] != "strong":
            continue
        for target in (other, item):
            key = target.org_id, target.author
            if key in sent:
                continue
            sent.add(key)
            notify(
                db,
                target.author,
                f"Possible match for report #{target.id} ({result['score']}%). "
                + result["decision_reason"]
                + " Check My reports before claiming.",
                target.org_id,
            )
    if review:
        reviewers = db.scalars(
            select(Member.user_id).where(
                Member.org_id == item.org_id,
                Member.accepted, ~Member.suspended,
                Member.role.in_(["owner", "admin"]),
                Member.user_id != item.author,
            )
        )
        for uid in reviewers:
            notify(
                db,
                uid,
                f"Manual review requested for report #{item.id}. "
                "Open Custody and choose Review matches.",
                item.org_id,
            )


@router.post("/reports", status_code=201)
def create(
    db: DB, user: Actor, details: str = FieldData(), photo: UploadFile | None = None
):
    data = parse_details(details)
    check_details(db, user, data)
    throttle.check(("report-write", user.id), 20)
    raw = photo.file.read(5242881) if photo else None
    item = Report(
        org_id=user.org_id, **data.model_dump(), author=user.id, photo=clean_photo(raw)
    )
    item.features = encode(item)
    db.add(item)
    db.flush()
    audit(db, user, "report.created", item.id)
    if item.visibility != "private" and not repeated_submission(db, item):
        notify_matches(db, item, candidates(db, item))
    db.commit()
    return public(item, user)


def parse_details(details):
    try:
        return Details.model_validate_json(details)
    except ValidationError as exc:
        error = exc.errors()[0]
        raise HTTPException(422, " ".join(map(str, error["loc"])) + " " + error["msg"])


def editable(db, user, rid, lock=False):
    query = select(Report).where(
        Report.id == rid, Report.org_id == user.org_id, Report.author == user.id
    )
    report = db.scalar(query.with_for_update() if lock else query)
    if not report or (db.info.get("assigned") and report.place_id != user.assignment):
        raise HTTPException(404, "Report unavailable")
    if report.status != "open" or report.tag:
        raise HTTPException(409, "Only open reports can be changed")
    if db.scalar(
        select(Claim.id).where(
            or_(Claim.found == rid, Claim.lost == rid),
            Claim.status.in_(["pending", "approved"]),
        )
    ):
        raise HTTPException(
            409, "This report has an active claim. Please wait for review."
        )
    return report


@router.get("/reports/{rid}/edit")
def edit_details(rid: int, db: DB, user: Actor):
    item = editable(db, user, rid)
    return dict(**public(item, user), secret=item.secret)


@router.put("/reports/{rid}")
def update_report(
    rid: int,
    db: DB,
    user: Actor,
    details: str = FieldData(),
    photo: UploadFile | None = None,
    remove_photo: bool = FieldData(False),
):
    data = parse_details(details)
    check_details(db, user, data)
    throttle.check(("report-write", user.id), 20)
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
    audit(db, user, "report.updated", rid)
    db.commit()
    return public(item, user)


@router.post("/reports/{rid}/withdraw")
def withdraw(rid: int, db: DB, user: Actor):
    item = editable(db, user, rid, lock=True)
    item.status = "withdrawn"
    audit(db, user, "report.withdrawn", rid)
    db.commit()
    return public(item, user)


def search(
    db,
    user,
    q,
    category,
    brand,
    colour,
    location,
    kind,
    status,
    start,
    end,
    place_id,
    country,
    city,
    org_id,
    offset,
    limit,
    mine=False,
    explore=False, sort='newest', visibility='',
):
    query = (
        select(Report, Organization.name, Organization.profile)
        .join(Organization, Organization.id == Report.org_id)
        .options(defer(Report.features), defer(Report.secret))
    )
    if user and visibility:
        query = query.where(Report.visibility == visibility)
    if user:
        query = query.where(
            Report.org_id == user.org_id,
            or_(
                Report.author == user.id,
                and_(Report.visibility != "private", Report.status == "open"),
            ),
        )
        if explore:
            query = query.where(Report.status == "open")
        if mine:
            query = query.where(Report.author == user.id)
        if user.role == "staff" and user.assignment:
            query = query.where(Report.place_id == user.assignment)
    else:
        if not db.get(PlatformConfig, 1).public_search:
            return []
        query = query.where(
            Organization.public,
            Organization.status == "active",
            Report.visibility == "public",
            Report.status == "open",
        )
        if org_id:
            query = query.where(Report.org_id == org_id)
    if q:
        fields = [Report.category, Report.colour, Report.brand]
        if user:
            fields += [
                Report.title,
                Report.description,
                Report.location,
                Report.distinctive,
            ]
        query = query.where(or_(*(f.icontains(q, autoescape=True) for f in fields)))
    for column, value in [
        (Report.category, category),
        (Report.brand, brand),
        (Report.colour, colour),
        (Organization.profile["country"].as_string(), country),
        (Organization.profile["city"].as_string(), city),
    ]:
        if value:
            query = query.where(column.icontains(value, autoescape=True))
    if location and user:
        query = query.where(Report.location.icontains(location, autoescape=True))
    if kind:
        query = query.where(Report.kind == kind)
    if status:
        query = query.where(Report.status == status)
    if start:
        query = query.where(Report.day >= start)
    if end:
        query = query.where(Report.day <= end)
    if place_id and user:
        place(db, user.org_id, place_id)
        descendants = {place_id}
        for child, parent in db.execute(
            select(Place.id, Place.parent)
            .where(Place.org_id == user.org_id)
            .order_by(Place.id)
        ):
            if parent in descendants:
                descendants.add(child)
        query = query.where(Report.place_id.in_(descendants))
    return [
        public(r, user, Organization(name=name, profile=profile) if not user else None)
        for r, name, profile in db.execute(
            query.order_by({'oldest': Report.id, 'day': Report.day.desc(), 'title': func.lower(Report.title), 'newest': Report.id.desc()}[sort], Report.id.desc()).offset(offset).limit(limit)
        )
    ]


@router.get("/reports")
def reports(
    db: DB,
    user: Actor,
    mine: bool = False,
    explore: bool = False,
    visibility: Literal["", "private", "public", "organization"] = "",
    sort: Literal["newest", "oldest", "day", "title"] = "newest",
    q: str = "",
    category: str = "",
    brand: str = "",
    colour: str = "",
    location: str = "",
    kind: str = "",
    status: str = "",
    start: date | None = None,
    end: date | None = None,
    place_id: int | None = None,
    country: str = "",
    city: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    return search(
        db,
        user,
        q,
        category,
        brand,
        colour,
        location,
        kind,
        status,
        start,
        end,
        place_id,
        country,
        city,
        None,
        offset,
        limit,
        mine,
        explore, sort, visibility,
    )


@router.get("/public")
def listings(
    db: DB,
    q: str = "",
    category: str = "",
    brand: str = "",
    colour: str = "",
    kind: str = "",
    start: date | None = None,
    end: date | None = None,
    country: str = "",
    city: str = "",
    org_id: int | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    return search(
        db,
        None,
        q,
        category,
        brand,
        colour,
        "",
        kind,
        "open",
        start,
        end,
        None,
        country,
        city,
        org_id,
        offset,
        limit,
    )


@router.get("/reports/{rid}/photo")
def photo(rid: int, db: DB, user: Actor):
    r = db.scalar(select(Report).where(Report.id == rid, Report.org_id == user.org_id))
    if (
        not r
        or (user.role == "staff" and user.assignment and r.place_id != user.assignment)
        or not r.photo
        or (
            r.author != user.id
            and (
                r.visibility == "private" or (r.status != "open" and not user.is_admin)
            )
        )
    ):
        raise HTTPException(404, "Image unavailable")
    return Response(r.photo, media_type="image/jpeg")


@router.get("/reports/{rid}/matches")
def matches(rid: int, db: DB, user: Actor):
    r = db.scalar(select(Report).where(Report.id == rid, Report.org_id == user.org_id))
    if (
        not r
        or r.author != user.id
        or r.status != "open"
        or (db.info.get("assigned") and r.place_id != user.assignment)
    ):
        raise HTTPException(404, "Open report required")
    return [
        dict(**public(other, user, db.get(Organization, other.org_id)), **result)
        for other, result in candidates(db, r)[:10]
    ]


@router.get("/notices")
def inbox(db: DB, user: Actor):
    return [
        dict(id=n.id, message=n.message, seen=n.seen, created=n.created)
        for n in db.scalars(
            select(Notice)
            .where(Notice.org_id == user.org_id, Notice.recipient == user.id)
            .order_by(Notice.id.desc())
        )
    ]


@router.post("/notices/read")
def read(db: DB, user: Actor):
    db.query(Notice).filter_by(org_id=user.org_id, recipient=user.id).update(
        {"seen": True}
    )
    db.commit()
    return {"ok": True}


@router.get("/totals")
def totals(db: DB, user: Actor):
    query = select(Report.kind, Report.author == user.id, func.count()).where(
        Report.org_id == user.org_id,
        Report.status == "open",
        or_(Report.author == user.id, Report.visibility != "private"),
    )
    if db.info.get("assigned"):
        query = query.where(Report.place_id == user.assignment)
    counts = dict(lost=0, found=0, mine=0)
    for kind, mine, count in db.execute(query.group_by(Report.kind, Report.author)):
        counts[kind] += count
        if mine:
            counts["mine"] += count
    return counts
