from typing import Literal
import re


def check_public_fields(*values):
    if any(
        re.search(r"@|https?://|(?:\d[ ().+~-]*){7}", value, re.I) for value in values
    ):
        raise ValueError("Keep contact details out of public fields")


from fastapi import APIRouter, HTTPException, UploadFile, Response
from pydantic import Field, HttpUrl, model_validator
from sqlalchemy import select, func

from auth import Actor, Admin, DB, Form, Identity, Platform
from models import User, Report, Claim, Notice
from organizations_schema import Audit, Member, Organization, Place, PlatformConfig
from matching import clean_photo
from limits import throttle

router = APIRouter()
TYPES = [
    "Educational institution",
    "Corporate office",
    "Shopping mall",
    "Airport",
    "Railway station",
    "Bus terminal",
    "Hotel",
    "Hospital",
    "Event venue",
    "Government organization",
    "Public facility",
    "Other",
]


class Profile(Form):
    name: str = Field(min_length=2, max_length=100)
    kind: str
    description: str = Field("", max_length=500)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    phone: str = Field("", max_length=30)
    website: HttpUrl | None = None
    country: str = Field(min_length=2, max_length=80)
    state: str = Field("", max_length=80)
    city: str = Field(min_length=2, max_length=80)
    address: str = Field("", max_length=250)
    timezone: str = Field("UTC", max_length=60)

    @model_validator(mode="after")
    def valid(self):
        check_public_fields(self.name, self.city)
        if self.kind not in TYPES:
            raise ValueError("Unknown organization type")
        return self


class Location(Form):
    parent: int | None = None
    kind: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=90)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)


class Invite(Form):
    email: str = Field(max_length=254)
    role: Literal["member", "staff", "admin"]
    place_id: int | None = None


class Policy(Form):
    public: bool
    share: bool
    window: int = Field(ge=1, le=3650)


class Configuration(Form):
    registration: bool
    public_search: bool


def audit(db, actor, action, target=None, org=None):
    db.add(
        Audit(actor=actor.id, org_id=org or actor.org_id, action=action, target=target)
    )


def alert(db, oid, uid, message):
    db.add(Notice(org_id=oid, recipient=uid, message=message))


def require_owner(user):
    if user.role != "owner":
        raise HTTPException(403, "Owner required")


def place(db, oid, pid):
    if pid is not None and not db.scalar(
        select(Place.id).where(Place.org_id == oid, Place.id == pid)
    ):
        raise HTTPException(404, "Unknown location")


def info(org):
    return dict(
        id=org.id,
        name=org.name,
        kind=org.kind,
        status=org.status,
        public=org.public,
        share=org.share,
        window=org.window,
        logo=bool(org.logo),
        **org.profile,
    )


@router.get("/organizations")
def memberships(db: DB, user: Identity):
    rows = db.execute(
        select(Organization, Member)
        .join(Member, Member.org_id == Organization.id)
        .where(Member.user_id == user.id, ~Member.suspended)
        .order_by(Organization.id)
    )
    return dict(
        types=TYPES,
        organizations=[
            dict(
                id=o.id,
                name=o.name,
                status=o.status,
                role=m.role,
                accepted=m.accepted,
                logo=bool(o.logo),
            )
            for o, m in rows
        ],
    )


@router.post("/organizations", status_code=201)
def register(data: Profile, db: DB, user: Identity):
    if not db.get(PlatformConfig, 1).registration:
        raise HTTPException(403, "Registration is paused")
    org = Organization(
        name=data.name,
        kind=data.kind,
        profile=data.model_dump(exclude={"name", "kind"}, mode="json"),
    )
    db.add(org)
    db.flush()
    db.add(Member(org_id=org.id, user_id=user.id, role="owner", accepted=True))
    audit(db, user, "organization.registered", org.id, org.id)
    db.commit()
    return info(org)


@router.get("/organization")
def details(user: Actor):
    return info(user.org)


@router.put("/organization")
def update(data: Profile, db: DB, user: Actor):
    require_owner(user)
    user.org.name, user.org.kind = data.name, data.kind
    user.org.profile = data.model_dump(exclude={"name", "kind"}, mode="json")
    audit(db, user, "organization.updated")
    db.commit()
    return info(user.org)


@router.post("/organization/logo")
def upload_logo(photo: UploadFile, db: DB, user: Actor):
    require_owner(user)
    user.org.logo = clean_photo(photo.file.read(5242881))
    audit(db, user, "organization.logo")
    db.commit()
    return {"ok": True}


@router.get("/organization/logo")
def logo(user: Actor):
    if not user.org.logo:
        raise HTTPException(404)
    return Response(user.org.logo, media_type="image/jpeg")


@router.put("/organization/policy")
def configure(data: Policy, db: DB, user: Actor):
    require_owner(user)
    if data.share and not data.public:
        raise HTTPException(422, "Enable public reports before sharing")
    user.org.public, user.org.share, user.org.window = (
        data.public,
        data.share,
        data.window,
    )
    audit(db, user, "organization.policy")
    db.commit()
    return info(user.org)


@router.get("/places")
def places(db: DB, user: Actor):
    return [
        dict(id=p.id, parent=p.parent, name=p.name, kind=p.kind, lat=p.lat, lng=p.lng)
        for p in db.scalars(
            select(Place).where(Place.org_id == user.org_id).order_by(Place.id)
        )
    ]


@router.post("/places", status_code=201)
def add_place(data: Location, db: DB, user: Admin):
    place(db, user.org_id, data.parent)
    if (data.lat is None) != (data.lng is None):
        raise HTTPException(422, "Supply both coordinates")
    p = Place(org_id=user.org_id, **data.model_dump())
    db.add(p)
    db.flush()
    audit(db, user, "place.added", p.id)
    db.commit()
    return {"id": p.id}


@router.get("/members")
def members(db: DB, user: Admin):
    return [
        dict(
            id=u.id, name=u.name, role=m.role, suspended=m.suspended, accepted=m.accepted, place_id=m.place_id
        )
        for u, m in db.execute(
            select(User, Member)
            .join(Member, Member.user_id == User.id)
            .where(Member.org_id == user.org_id)
        )
    ]


def invite(db, user, oid, data):
    org = db.get(Organization, oid)
    if not org or org.status != "active":
        raise HTTPException(404, "Active organization required")
    place(db, oid, data.place_id)
    recipient = db.scalar(select(User).where(User.email == data.email.lower()))
    if not recipient:
        raise HTTPException(404, "Invite an existing account")
    row = db.get(Member, (oid, recipient.id))
    if row and row.role == "owner":
        raise HTTPException(409, "Owner role is protected")
    if not row:
        row = Member(user_id=recipient.id, org_id=oid)
        db.add(row)
    if row.role == data.role and row.place_id == data.place_id:
        return {"ok": True}
    row.role, row.place_id = data.role, data.place_id
    alert(
        db,
        recipient.home,
        recipient.id,
        f"{org.name} · {data.role} access. Check Organizations.",
    )
    audit(db, user, "membership." + data.role, recipient.id, oid)
    db.commit()
    return {"ok": True}


@router.post("/members")
def assign(data: Invite, db: DB, user: Actor):
    require_owner(user)
    return invite(db, user, user.org_id, data)


@router.post("/organizations/{oid}/accept")
def accept(oid: int, db: DB, user: Identity):
    row = db.get(Member, (oid, user.id))
    if not row or row.suspended or db.get(Organization, oid).status != "active":
        raise HTTPException(404, "Invitation unavailable")
    if not row.accepted:
        row.accepted = True
        audit(db, user, "membership.accepted", user.id, oid)
        db.commit()
    return {"ok": True}


@router.get("/audit")
def history(db: DB, user: Admin):
    return [
        dict(action=a.action, target=a.target, actor=a.actor, created=a.created)
        for a in db.scalars(
            select(Audit)
            .where(Audit.org_id == user.org_id)
            .order_by(Audit.id.desc())
            .limit(100)
        )
    ]


@router.get("/platform")
def platform(db: DB, user: Platform):
    month = func.substr(Claim.handed_at.cast(__import__("sqlalchemy").String), 1, 7)
    recoveries = (
        select(month, func.count())
        .where(Claim.status == "completed")
        .group_by(month)
        .order_by(month)
    )
    config = db.get(PlatformConfig, 1)
    counts = dict(
        db.execute(select(Report.org_id, func.count()).group_by(Report.org_id)).all()
    )
    active = dict(
        db.execute(
            select(Organization.status, func.count()).group_by(Organization.status)
        ).all()
    )
    return dict(
        organizations=[
            dict(**info(o), reports=counts.get(o.id, 0))
            for o in db.scalars(select(Organization).order_by(Organization.id))
        ],
        statuses=active,
        users=db.query(User).count(),
        reports=sum(counts.values()),
        recovered=db.query(Claim).filter_by(status="completed").count(),
        registration=config.registration,
        public_search=config.public_search,
        activity=trends(db, None),
        handovers=[dict(month=m, count=n) for m, n in db.execute(recoveries)],
        reporters=db.scalar(select(func.count(func.distinct(Report.author)))),
        throttled=throttle.blocked,
        alerts=[
            dict(action=a.action, org=a.org_id, created=a.created)
            for a in db.scalars(
                select(Audit)
                .where(
                    Audit.action.in_(
                        ["moderation.hidden", "organization.suspended", "rate.limit"]
                    )
                )
                .order_by(Audit.id.desc())
                .limit(50)
            )
        ],
    )


def trends(db, oid):
    month = func.substr(Report.day.cast(__import__("sqlalchemy").String), 1, 7)
    query = (
        select(month, Report.kind, func.count())
        .group_by(month, Report.kind)
        .order_by(month)
    )
    if oid is not None:
        query = query.where(Report.org_id == oid)
    return [dict(month=m, kind=k, count=n) for m, k, n in db.execute(query)]


@router.put("/platform")
def settings(data: Configuration, db: DB, user: Platform):
    config = db.get(PlatformConfig, 1)
    config.registration, config.public_search = data.registration, data.public_search
    audit(db, user, "platform.settings", org=2)
    db.commit()
    return data


@router.post("/platform/{oid}/members")
def platform_assign(oid: int, data: Invite, db: DB, user: Platform):
    return invite(db, user, oid, data)


@router.post("/platform/{oid}/{status}")
def decision(oid: int, status: Literal["active", "suspended"], db: DB, user: Platform):
    org = db.get(Organization, oid, with_for_update=True)
    if not org or oid == 2:
        raise HTTPException(409, "Organization unavailable")
    if org.status != status:
        org.status = status
        for uid in db.scalars(
            select(Member.user_id).where(Member.org_id == oid, Member.accepted, ~Member.suspended)
        ):
            alert(
                db, db.get(User, uid).home, uid, f"{org.name} · organization {status}"
            )
        audit(db, user, "organization." + status, oid, oid)
        db.commit()
    return info(org)
