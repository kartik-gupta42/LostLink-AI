from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base
from schema_v1 import User

AccessBase = declarative_base()


class LoginSession(AccessBase):
    __tablename__ = "login_sessions"
    id = Column(String(64), primary_key=True)
    user_id = Column(
        Integer, ForeignKey(User.id, ondelete="CASCADE"), nullable=False, index=True
    )
    expires = Column(DateTime(timezone=True), nullable=False, index=True)


class MailCode(AccessBase):
    __tablename__ = "mail_codes"
    email = Column(String(254), primary_key=True)
    purpose = Column(String(16), primary_key=True)
    digest = Column(String(64), nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False)
    attempts = Column(Integer, default=0, nullable=False)


class Complaint(AccessBase):
    __tablename__ = "complaints"
    report_id = Column(Integer, primary_key=True)
    author = Column(Integer, primary_key=True)
    org_id = Column(Integer, nullable=False, index=True)
    reason = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")
