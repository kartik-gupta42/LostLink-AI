"""Preserve legacy rows and separate new individuals from the legacy organization."""

import os
from alembic import op
import sqlalchemy as sa
from organizations_schema import OrgBase, seed

revision = "003"
down_revision = "002"


def upgrade():
    conn = op.get_bind()
    OrgBase.metadata.create_all(conn, checkfirst=False)
    seed(conn, os.getenv("LEGACY_ORG_NAME", "Campus demonstration"))
    op.add_column(
        "users",
        sa.Column("platform", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users", sa.Column("home", sa.Integer, nullable=False, server_default="1")
    )
    op.create_foreign_key("users_home_fk", "users", "organizations", ["home"], ["id"])
    op.execute("""INSERT INTO memberships (org_id,user_id,role,accepted)
                  SELECT 1,id,CASE WHEN admin THEN 'admin' ELSE 'member' END,true FROM users""")
    for name in ("reports", "claims", "notices", "passports"):
        op.add_column(
            name, sa.Column("org_id", sa.Integer, nullable=False, server_default="1")
        )
        op.create_foreign_key(
            name + "_org_fk", name, "organizations", ["org_id"], ["id"]
        )
        op.create_index("ix_" + name + "_org_id", name, ["org_id"])
        op.alter_column(name, "org_id", server_default=None)
    for field, default in dict(
        brand="",
        colour="",
        distinctive="",
        contact="in-app",
        visibility="organization",
        custody="unassigned",
    ).items():
        op.add_column(
            "reports",
            sa.Column(field, sa.String, nullable=False, server_default=default),
        )
    for field, table in [("place_id", "places"), ("merged_into", "reports")]:
        op.add_column("reports", sa.Column(field, sa.Integer))
        op.create_foreign_key(field + "_fk", "reports", table, [field], ["id"])
    op.add_column("reports", sa.Column("tag", sa.String))
    op.create_unique_constraint("unique_report_tag", "reports", ["tag"])
    for field in ("request", "supplement"):
        op.add_column("claims", sa.Column(field, sa.String))


def downgrade():
    raise RuntimeError(
        "Refusing to flatten tenant data. Restore the pre-upgrade backup separately."
    )
