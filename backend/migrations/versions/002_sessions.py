from alembic import op
from access import LoginSession

revision = "002"
down_revision = "001"


def upgrade():
    LoginSession.__table__.create(op.get_bind())


def downgrade():
    LoginSession.__table__.drop(op.get_bind())
