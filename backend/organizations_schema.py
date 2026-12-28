"""Organization records introduced by migration 003."""

from sqlalchemy import (
    Boolean,
    Float,
    Column,
    Integer,
    String,
    ForeignKey,
    JSON,
    UniqueConstraint,
    LargeBinary,
)
from sqlalchemy.orm import declarative_base
from schema_v1 import User, Report, stamp

OrgBase = declarative_base()


class Organization(OrgBase):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    profile = Column(JSON, default=dict, nullable=False)
    logo = Column(LargeBinary)
    status = Column(String, nullable=False, default="pending")
    public = Column(Boolean, nullable=False, default=False)
    share = Column(Boolean, nullable=False, default=False)
    window = Column(Integer, nullable=False, default=90)
    created = stamp()


def tenant():
    return Column(Integer, ForeignKey(Organization.id), index=True, nullable=False)


class Place(OrgBase):
    __tablename__ = "places"
    id = Column(Integer, primary_key=True)
    org_id = tenant()
    parent = Column(Integer, ForeignKey("places.id"))
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    lat = Column(Float)
    lng = Column(Float)


class Member(OrgBase):
    __tablename__ = "memberships"
    org_id = Column(Integer, ForeignKey(Organization.id), primary_key=True)
    user_id = Column(Integer, ForeignKey(User.id), primary_key=True)
    role = Column(String, nullable=False)
    accepted = Column(Boolean, default=False, nullable=False)
    place_id = Column(Integer, ForeignKey("places.id"))


class Audit(OrgBase):
    __tablename__ = "audit_events"
    id = Column(Integer, primary_key=True)
    org_id = tenant()
    actor = Column(Integer, ForeignKey(User.id))
    action = Column(String, nullable=False)
    target = Column(Integer)
    created = stamp()


class Custody(OrgBase):
    __tablename__ = "custody_events"
    id = Column(Integer, primary_key=True)
    org_id = tenant()
    report_id = Column(Integer, ForeignKey(Report.id), index=True, nullable=False)
    actor = Column(Integer, ForeignKey(User.id), nullable=False)
    status = Column(String, nullable=False)
    detail = Column(String, nullable=False)
    created = stamp()


class Duplicate(OrgBase):
    __tablename__ = "duplicate_reviews"
    id = Column(Integer, primary_key=True)
    org_id = tenant()
    primary_id = Column(Integer, ForeignKey(Report.id), nullable=False)
    other_id = Column(Integer, ForeignKey(Report.id), nullable=False)
    action = Column(String, nullable=False)
    __table_args__ = (UniqueConstraint("primary_id", "other_id"),)


class PlatformConfig(OrgBase):
    __tablename__ = "platform_config"
    id = Column(Integer, primary_key=True)
    registration = Column(Boolean, nullable=False, default=True)
    public_search = Column(Boolean, nullable=False, default=True)


def seed(connection, name):
    connection.execute(
        Organization.__table__.insert(),
        [
            dict(
                name=name, kind="Educational institution", status="active", public=False
            ),
            dict(
                name="Individual users",
                kind="Public facility",
                status="active",
                public=True,
            ),
        ],
    )
    connection.execute(PlatformConfig.__table__.insert(), dict(id=1))
