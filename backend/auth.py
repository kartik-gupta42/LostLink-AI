import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db import database
from schema_v1 import User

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
        payload = jwt.decode(session or "", key, algorithms=["HS256"],
                             options={"require": ["sub", "exp"]})
        user = db.get(User, int(payload["sub"]))
        if user:
            return user
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Please sign in")


Actor = Annotated[User, Depends(current)]


def administrator(user: Actor):
    if not user.admin:
        raise HTTPException(403, "Administrator required")
    return user


Admin = Annotated[User, Depends(administrator)]


@router.get("/me")
def profile(user: Actor):
    return dict(id=user.id, name=user.name, email=user.email, admin=user.admin)


def start(user, response):
    token = jwt.encode({"sub": str(user.id), "exp": datetime.now(timezone.utc)
                        + timedelta(hours=4)}, key, algorithm="HS256")
    response.set_cookie("session", token, httponly=True, samesite="strict",
                        max_age=14400, path="/api")
    return profile(user)


@router.post("/register", status_code=201)
def register(data: Registration, db: DB, response: Response):
    user = User(name=data.name.strip(), email=data.email.lower(),
                password=hasher.hash(data.password))
    if len(user.name) < 2:
        raise HTTPException(422, "Enter your name")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    return start(user, response)


@router.post("/login")
def login(data: Login, db: DB, response: Response):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    try:
        if user and hasher.verify(user.password, data.password):
            return start(user, response)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Invalid email or password")


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session", path="/api")
    return {"ok": True}

