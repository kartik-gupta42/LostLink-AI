"""Runtime extensions. Historical migrations import only the frozen base tables."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from schema_v1 import Base, User, Report, Claim, Notice, Passport
from organizations_schema import Organization, Place, Member, tenant

Member.suspended = Column(Boolean, default=False, nullable=False)
User.suspended = Column(Boolean, default=False, nullable=False)
User.verified = Column(Boolean, default=False, nullable=False)
User.platform = Column(Boolean, default=False, nullable=False)
User.home = Column(Integer, ForeignKey(Organization.id), default=2, nullable=False)
for model in (Report, Claim, Notice, Passport):
    model.org_id = tenant()
Report.visibility = Column(String, default="organization", nullable=False)
Report.place_id = Column(Integer, ForeignKey(Place.id))
Report.brand = Column(String, default="", nullable=False)
Report.colour = Column(String, default="", nullable=False)
Report.distinctive = Column(String, default="", nullable=False)
Report.contact = Column(String, default="in-app", nullable=False)
Report.custody = Column(String, default="unassigned", nullable=False)
Report.tag = Column(String, unique=True)
Report.merged_into = Column(Integer, ForeignKey("reports.id"))
Claim.request = Column(String)
Claim.supplement = Column(String)
