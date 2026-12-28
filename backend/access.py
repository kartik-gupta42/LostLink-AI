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
