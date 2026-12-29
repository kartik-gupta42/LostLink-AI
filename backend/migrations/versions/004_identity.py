"""Mailbox verification and expiring single-use challenges."""
from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"


def upgrade():
    op.add_column("users", sa.Column("verified", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table("mail_codes",
        sa.Column("email", sa.String(254), primary_key=True),
        sa.Column("purpose", sa.String(16), primary_key=True),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False))


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to avoid deleting verification records.")
