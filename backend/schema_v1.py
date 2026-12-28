"""Frozen initial schema. Use a new revision for subsequent changes."""
from datetime import datetime, timezone
from sqlalchemy import (Column, Integer, String, Date, DateTime, ForeignKey,
                        Float, Boolean, JSON, LargeBinary, UniqueConstraint, Index, text)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def ref(table):
    return Column(Integer, ForeignKey(table + ".id"), nullable=False, index=True)


def stamp():
    return Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    admin = Column(Boolean, default=False)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    author = ref("users")
    kind = Column(String, nullable=False)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    description = Column(String, nullable=False)
    location = Column(String, nullable=False)
    lat = Column(Float)
    lng = Column(Float)
    day = Column(Date, nullable=False)
    status = Column(String, index=True, default="open")
    photo = Column(LargeBinary)
    secret = Column(String, nullable=False)
    features = Column(JSON, nullable=False)
    created = stamp()


class Claim(Base):
    __tablename__ = "claims"
    id = Column(Integer, primary_key=True)
    claimant = ref("users")
    found = ref("reports")
    lost = Column(Integer, ForeignKey("reports.id"))
    evidence = Column(String, nullable=False)
    status = Column(String, default="pending")
    reviewer = Column(Integer, ForeignKey("users.id"))
    reviewed = Column(DateTime(timezone=True))
    note = Column(String)
    handed_by = Column(Integer, ForeignKey("users.id"))
    handed_at = Column(DateTime(timezone=True))
    receipt = Column(String)
    created = stamp()
    __table_args__ = (
        UniqueConstraint("claimant", "found"),
        *(Index("winner_" + field, field, unique=True,
                postgresql_where=text("status IN ('approved','completed')"),
                sqlite_where=text("status IN ('approved','completed')"))
          for field in ("found", "lost")),
    )


class Notice(Base):
    __tablename__ = "notices"
    id = Column(Integer, primary_key=True)
    recipient = ref("users")
    message = Column(String)
    seen = Column(Boolean, default=False)
    created = stamp()


class Passport(Base):
    __tablename__ = "passports"
    id = Column(Integer, primary_key=True)
    owner = ref("users")
    label = Column(String)
    token = Column(String, unique=True)
    last_ping = Column(DateTime(timezone=True))

