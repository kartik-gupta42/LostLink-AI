"""Separate global and workspace suspension, and a moderation queue."""
from alembic import op
import sqlalchemy as sa

revision = "005"
down_revision = "004"


def upgrade():
    for table in ("users", "memberships"):
        op.add_column(table, sa.Column("suspended", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table("complaints",
        sa.Column("report_id", sa.Integer(), primary_key=True),
        sa.Column("author", sa.Integer(), primary_key=True),
        sa.Column("org_id", sa.Integer(), nullable=False, index=True),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False))


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to preserve moderation records.")
