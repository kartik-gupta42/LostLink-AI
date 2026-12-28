import os
import secrets
from limits import throttle
from access import LoginSession
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Header, Query, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db import database
from models import User
from organizations_schema import Member, Organization

DB = Annotated[Session, Depends(database)]
key = os.environ["JWT_SECRET"]
if len(key) < 32:
    raise RuntimeError("Set a random JWT_SECRET of at least 32 characters")
hasher = PasswordHasher()
router = APIRouter()


class Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Login(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=10, max_length=128)


class Registration(Login):
    name: str = Field(min_length=2, max_length=60)


def current(db: DB, session: str | None = Cookie(None)):
    try:
        payload = jwt.decode(
            session or "",
            key,
            algorithms=["HS256"],
            options={"require": ["sub", "exp", "jti"]},
        )
        user = db.get(User, int(payload["sub"]))
        active = db.scalar(
            select(LoginSession).where(
                LoginSession.id == payload["jti"],
                LoginSession.expires > datetime.now(timezone.utc),
            )
        )
        if user and active and active.user_id == user.id:
            return user
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Please sign in")


Identity = Annotated[User, Depends(current)]


def scoped(
    db: DB,
    user: Identity,
    x_organization: int | None = Header(None),
    workspace: int | None = Query(None),
):
    if x_organization and workspace and x_organization != workspace:
        raise HTTPException(403, "Conflicting workspace selection")
    oid = x_organization or workspace or user.home
    member = db.get(Member, (oid, user.id))
    org = db.get(Organization, oid)
    if not member or not member.accepted or not org or org.status != "active":
        raise HTTPException(403, "Active membership required")
    user.org_id, user.role, user.org = oid, member.role, org
    user.is_admin = member.role in ("owner", "admin")
    user.assignment = member.place_id
    db.info["org"] = oid
    db.info["assigned"] = member.place_id if member.role == "staff" else None
    return user


Actor = Annotated[User, Depends(scoped)]


def superuser(user: Identity):
    if not user.platform:
        raise HTTPException(403, "Platform administrator required")
    return user


Platform = Annotated[User, Depends(superuser)]


def claim_in_scope(db, claim):
    assigned = db.info.get("assigned")
    if not assigned:
        return True
    from models import Report

    return all(
        db.get(Report, rid).place_id == assigned
        for rid in (claim.found, claim.lost) if rid is not None
    )


def administrator(user: Actor):
    if not user.is_admin:
        raise HTTPException(403, "Administrator required")
    return user


Admin = Annotated[User, Depends(administrator)]


@router.get("/me")
def profile(user: Identity):
    return dict(
        id=user.id,
        name=user.name,
        email=user.email,
        home=user.home,
        platform=user.platform,
    )


@router.get("/workspace")
def workspace_info(user: Actor):
    return dict(
        id=user.org_id,
        name=user.org.name,
        role=user.role,
        admin=user.is_admin,
        public=user.org.public,
        share=user.org.share,
        window=user.org.window,
    )


def start(user, response, db):
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=4)
    identifier = secrets.token_hex(32)
    db.execute(delete(LoginSession).where(LoginSession.expires <= now))
    db.add(LoginSession(id=identifier, user_id=user.id, expires=expires))
    db.commit()
    token = jwt.encode(
        {"sub": str(user.id), "exp": expires, "jti": identifier}, key, algorithm="HS256"
    )
    response.set_cookie(
        "session", token, httponly=True, samesite="strict", max_age=14400, path="/api"
    )
    return profile(user)


@router.post("/register", status_code=201)
def register(data: Registration, db: DB, response: Response):
    throttle.check(("registration", data.email.lower()), 5)
    user = User(
        name=data.name.strip(),
        email=data.email.lower(),
        password=hasher.hash(data.password),
    )
    if len(user.name) < 2:
        raise HTTPException(422, "Enter your name")
    db.add(user)
    try:
        db.flush()
        db.add(Member(org_id=user.home, user_id=user.id, role="member", accepted=True))
        return start(user, response, db)
    except IntegrityError:
        raise HTTPException(409, "Email already registered")


@router.post("/login")
def login(data: Login, db: DB, response: Response):
    throttle.check(("login", data.email.lower()), 10)
    user = db.scalar(
        select(User).where(User.email == data.email.lower()).with_for_update()
    )
    try:
        if user and hasher.verify(user.password, data.password):
            return start(user, response, db)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Invalid email or password")


@router.post("/logout")
def logout(response: Response, db: DB, session: str | None = Cookie(None)):
    try:
        payload = jwt.decode(session or "", key, algorithms=["HS256"])
        db.execute(delete(LoginSession).where(LoginSession.id == payload.get("jti")))
        db.commit()
    except jwt.InvalidTokenError:
        pass
    response.delete_cookie("session", path="/api")
    return {"ok": True}


class Rename(Form):
    name: str = Field(min_length=2, max_length=60)


class PasswordChange(BaseModel):
    current: str = Field(min_length=10, max_length=128)
    password: str = Field(min_length=10, max_length=128)


@router.patch("/me")
def rename(data: Rename, user: Identity, db: DB):
    user.name = data.name
    db.commit()
    return profile(user)


@router.post("/me/password")
def change_password(data: PasswordChange, user: Identity, db: DB, response: Response):
    throttle.check(("password-change", user.id), 5)
    db.refresh(user, with_for_update=True)
    try:
        hasher.verify(user.password, data.current)
    except VerifyMismatchError:
        raise HTTPException(403, "Current password is incorrect")
    if data.current == data.password:
        raise HTTPException(422, "Choose a different password")
    user.password = hasher.hash(data.password)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    return start(user, response, db)


@router.post("/me/sign-out-all")
def revoke_all(user: Identity, db: DB, response: Response):
    db.refresh(user, with_for_update=True)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    db.commit()
    response.delete_cookie("session", path="/api")
    return {"ok": True}
